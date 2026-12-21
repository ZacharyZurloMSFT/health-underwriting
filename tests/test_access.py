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


def test_container_apps_bearer_principal_keeps_tenant_and_object_id_checks():
    payload = {
        "auth_typ": "Bearer",
        "claims": [
            {"typ": "tid", "val": "tenant-a"},
            {"typ": "tid", "val": "tenant-a"},
            {"typ": "http://schemas.microsoft.com/identity/claims/objectidentifier", "val": "reviewer-a"},
            {"typ": "oid", "val": "reviewer-a"},
            {"typ": "roles", "val": access.REVIEWER},
        ],
    }

    def encode():
        return base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")

    assert access.parse_easyauth(encode(), "tenant-a") == access.User(
        "reviewer-a", frozenset({access.REVIEWER})
    )
    assert access.parse_easyauth(encode(), "tenant-b") is None
    payload["auth_typ"] = "facebook"
    assert access.parse_easyauth(encode(), "tenant-a") is None
    payload["auth_typ"] = "Bearer"
    payload["claims"].append({"typ": "oid", "val": "reviewer-b"})
    assert access.parse_easyauth(encode(), "tenant-a") is None
