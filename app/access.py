"""Authorization for requests received behind Container Apps authentication."""
import asyncio
import base64
import binascii
import json
import logging
import os
import re
from dataclasses import dataclass

from fastapi import FastAPI, Request
from starlette.responses import JSONResponse

from app.config import load_settings
from app.storage import load_application

ADMIN = "InsureAI.Admin"
REVIEWER = "InsureAI.Reviewer"
logger = logging.getLogger("underwriting_assistant.access")
_EASY_AUTH_SCHEMES = {"aad", "azureactivedirectory", "bearer"}


@dataclass(frozen=True)
class User:
    object_id: str
    roles: frozenset[str]

    @property
    def admin(self) -> bool:
        return ADMIN in self.roles

    def owns(self, owner: str | None) -> bool:
        return self.admin or owner == self.object_id


def parse_easyauth(principal: str, tenant_id: str) -> User | None:
    if not principal or len(principal) > 32_768 or not tenant_id:
        logger.warning("Easy Auth principal missing or unusable: present=%s tenant_configured=%s",
                       bool(principal), bool(tenant_id))
        return None
    try:
        padded = principal + "=" * (-len(principal) % 4)
        payload = json.loads(base64.b64decode(padded, altchars=b"-_", validate=True))
        provider = payload.get("auth_typ") or payload.get("identityProvider")
        values: dict[str, list[str]] = {}
        for claim in payload["claims"]:
            values.setdefault(claim["typ"], []).append(claim["val"])
        tenants = values.get("tid", []) + values.get("http://schemas.microsoft.com/identity/claims/tenantid", [])
        oids = values.get("oid", []) + values.get("http://schemas.microsoft.com/identity/claims/objectidentifier", [])
        # Container Apps can label its Entra principal Bearer; only the protected
        # ingress's principal header is trusted, never a browser Authorization header.
        if (not isinstance(provider, str) or provider.lower() not in _EASY_AUTH_SCHEMES
                or set(tenants) != {tenant_id} or len(set(oids)) != 1
                or not isinstance(oids[0], str) or not oids[0]):
            logger.warning("Easy Auth principal rejected: unexpected scheme, tenant, or object ID")
            return None
        roles = frozenset(values.get("roles", []) + values.get("http://schemas.microsoft.com/ws/2008/06/identity/claims/role", []))
        return User(oids[0], roles)
    except (AttributeError, KeyError, TypeError, ValueError, binascii.Error):
        logger.warning("Easy Auth principal could not be decoded")
        return None


def install_access_control(app: FastAPI) -> None:
    @app.middleware("http")
    async def require_assignment(request: Request, call_next):
        path = request.url.path.rstrip("/")
        if path == "/healthz":
            return await call_next(request)

        # The edge validates the header. The API must only receive calls from
        # the same-replica Next.js proxy, with Uvicorn proxy headers disabled.
        if request.client is None or request.client.host not in {"127.0.0.1", "::1"}:
            return JSONResponse({"detail": "This API is not a public ingress"}, status_code=403)

        demo = (
            os.getenv("INSUREAI_LOCAL_DEMO") == "true"
            and not os.getenv("CONTAINER_APP_NAME")
        )
        user = User("local-demo", frozenset({ADMIN})) if demo else parse_easyauth(
            request.headers.get("x-ms-client-principal", ""), os.getenv("INSUREAI_TENANT_ID", "")
        )
        if user is None:
            return JSONResponse({"detail": "Entra sign-in is required"}, status_code=401)
        if not user.roles.intersection({ADMIN, REVIEWER}):
            return JSONResponse({"detail": "InsureAI app assignment is required"}, status_code=403)
        if not demo and (
            request.headers.get("sec-fetch-site") == "cross-site"
            or (request.method not in {"GET", "HEAD", "OPTIONS"}
                and (not os.getenv("INSUREAI_PUBLIC_ORIGIN")
                     or request.headers.get("origin") != os.getenv("INSUREAI_PUBLIC_ORIGIN")))
        ):
            return JSONResponse({"detail": "The request must come from the app origin"}, status_code=403)

        admin_paths = ("/api/admin", "/api/claims", "/api/end-user", "/api/orchestrate", "/api/conversations")
        config_paths = ("/api/policies", "/api/prompts", "/api/analyzer", "/api/apple-health-policies")
        if not user.admin and (
            any(path == prefix or path.startswith(prefix + "/") for prefix in admin_paths)
            or (request.method not in {"GET", "HEAD"} and
                any(path == prefix or path.startswith(prefix + "/") for prefix in config_paths))
        ):
            return JSONResponse({"detail": "Administrator role required"}, status_code=403)

        match = re.match(r"^/api/applications/([^/]+)", path)
        if match:
            case_id = match.group(1)
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", case_id):
                return JSONResponse({"detail": "Application not found"}, status_code=404)
            if not user.admin:
                case = await asyncio.to_thread(load_application, load_settings().app.storage_root, case_id)
                if case is None or not user.owns(case.owner_object_id):
                    return JSONResponse({"detail": "Application not found"}, status_code=404)

        request.state.user = user
        response = await call_next(request)
        if path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response
