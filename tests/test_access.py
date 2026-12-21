import base64
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import access


def principal(tenant: str, oid: str, roles: list[str]) -> str:
    claims = [{"typ": "tid", "val": tenant}, {"typ": "oid", "val": oid}]
    claims.extend({"typ": "roles", "val": role} for role in roles)
    return base64.b64encode(json.dumps({"auth_typ": "aad", "claims": claims}).encode()).decode()


def test_case_access_and_role_assignment(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setenv("INSUREAI_TENANT_ID", "approved-tenant")
    monkeypatch.delenv("INSUREAI_LOCAL_DEMO", raising=False)
    monkeypatch.setattr(access, "load_application", lambda *_: SimpleNamespace(owner_object_id="reviewer"))
    app = FastAPI()
    access.install_access_control(app)

    @app.get("/api/applications/{case_id}")
    def document(case_id: str):
        return {"id": case_id}

    with TestClient(app, client=("127.0.0.1", 9001)) as client:
        def get(tenant, user, roles):
            return client.get("/api/applications/case-1", headers={
                "x-ms-client-principal": principal(tenant, user, roles),
            })

        assert client.get("/api/applications/case-1").status_code == 401
        assert get("wrong-tenant", "reviewer", [access.REVIEWER]).status_code == 401
        assert get("approved-tenant", "reviewer", []).status_code == 403
        assert get("approved-tenant", "other-reviewer", [access.REVIEWER]).status_code == 404
        assert get("approved-tenant", "reviewer", [access.REVIEWER]).status_code == 200


def test_authentication_header_is_rejected_without_local_ingress(monkeypatch):
    monkeypatch.setenv("INSUREAI_TENANT_ID", "approved-tenant")
    app = FastAPI()
    access.install_access_control(app)
    with TestClient(app, client=("192.0.2.10", 9001)) as client:
        assert client.get("/api/applications", headers={
            "x-ms-client-principal": principal("approved-tenant", "reviewer", [access.ADMIN]),
        }).status_code == 403
