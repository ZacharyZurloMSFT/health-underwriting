from datetime import date, datetime, timezone
import json
from types import SimpleNamespace

import httpx
from fastapi.testclient import TestClient

import api_server
from app.agents import foundry_invoker
from app.end_user.user_session import EndUserSessionStore
from app.pilot_state import PilotState
from app.rag.foundry_iq import PolicyEvidence
from app.storage import ApplicationMetadata, StoredFile
from scripts.evaluate_reviewed_cases import evaluate


def test_private_document_served_by_case_api(monkeypatch):
    monkeypatch.setenv("INSUREAI_LOCAL_DEMO", "true")
    monkeypatch.delenv("CONTAINER_APP_NAME", raising=False)
    stored = StoredFile(
        filename="Synthetic case #1.pdf",
        path="blob://applications/case-1/files/test.pdf",
        url="https://private.blob.core.windows.net/applications/test.pdf",
    )
    case = ApplicationMetadata(
        id="case-1", created_at="2026-12-21", external_reference=None,
        status="pending", files=[stored],
    )
    monkeypatch.setattr(api_server, "load_application", lambda *_: case)
    monkeypatch.setattr(api_server, "load_file_content", lambda _: b"%PDF-1.4\nsynthetic")
    url = api_server.application_to_dict(case)["files"][0]["url"]
    assert url == "/api/applications/case-1/files/Synthetic%20case%20%231.pdf"
    client = TestClient(api_server.app, client=("127.0.0.1", 9001))
    response = client.get(url)
    assert response.status_code == 200
    assert response.headers["Content-Type"] == "application/pdf"
    assert response.content == b"%PDF-1.4\nsynthetic"
    assert client.get("/api/applications/case-1/files/unregistered.pdf").status_code == 404


def test_iq_file_reference_becomes_a_structured_policy_citation():
    ref = {
        "type": "file",
        "docName": "demo-policy.txt",
        "citationUrl": "https://private.search.windows.net/indexes/policy/docs/1",
        "sourceData": {"snippet": "Title: Example\nPolicy ID: DEMO-1\nVersion: 1.2\nRetain source."},
    }
    metadata = api_server.iq_metadata(PolicyEvidence("model context", [ref, ref]))
    assert metadata["citations"] == [{
        "policy_id": "DEMO-1", "policy_name": "Example", "version": "1.2",
        "source": "foundry_iq", "document_name": "demo-policy.txt", "chunk_type": "policy excerpt",
        "excerpt": "Title: Example\nPolicy ID: DEMO-1\nVersion: 1.2\nRetain source.",
    }]


def test_conversations_survive_new_store_instances_and_remain_case_scoped(tmp_path, monkeypatch):
    monkeypatch.delenv("AZURE_COSMOS_ENDPOINT", raising=False)
    monkeypatch.delenv("CONTAINER_APP_NAME", raising=False)
    conversation = {"id": "c1", "application_id": "case-1", "messages": []}
    api_server.save_conversation(str(tmp_path), "case-1", conversation)
    assert api_server.load_conversation(str(tmp_path), "case-1", "c1") == conversation
    assert api_server.load_conversation(str(tmp_path), "case-2", "c1") is None
    assert PilotState(str(tmp_path)).delete("conversation", "case-1", "c1")
    assert api_server.load_conversation(str(tmp_path), "case-1", "c1") is None


def test_synthetic_session_survives_restart_without_cross_owner_reads(tmp_path, monkeypatch):
    monkeypatch.setenv("UW_APP_STORAGE_ROOT", str(tmp_path))
    monkeypatch.delenv("AZURE_COSMOS_ENDPOINT", raising=False)
    monkeypatch.delenv("CONTAINER_APP_NAME", raising=False)
    session = EndUserSessionStore().create_session(
        "Synthetic", "Tester", date(1980, 1, 2), owner_object_id="reviewer-a",
    )
    store = EndUserSessionStore()
    assert store.get_session(session.session_id, "reviewer-b") is None
    assert not store.delete_session(session.session_id, "reviewer-b")
    assert store.get_session(session.session_id, "reviewer-a").profile.date_of_birth == date(1980, 1, 2)
    assert store.delete_session(session.session_id, "reviewer-a")


def test_review_evaluation_checks_fields_versions_and_disposition():
    scores = evaluate([{
        "case_id": "synthetic-1", "synthetic": True, "reviewed_by": "qa-fixture",
        "expected": {
            "fields": {"missing_consent": True}, "policy_versions": [["DEMO-01", "1.0"]],
            "disposition": "request_information",
        },
        "actual": {
            "fields": {"missing_consent": False}, "policy_versions": [["DEMO-01", "2.0"]],
            "disposition": "request_information",
        },
    }])
    assert scores == {"cases": 1, "evidence": 0, "policy": 0, "disposition": 1}


def test_unconfigured_claims_cannot_accept_work(monkeypatch):
    monkeypatch.setenv("INSUREAI_LOCAL_DEMO", "true")
    monkeypatch.setenv("DATABASE_BACKEND", "json")
    monkeypatch.setenv("AUTO_CLAIMS_ENABLED", "true")
    monkeypatch.delenv("CONTAINER_APP_NAME", raising=False)
    client = TestClient(api_server.app, client=("127.0.0.1", 9001))
    assert client.get("/api/config/features").json()["automotive_claims_enabled"] is False
    response = client.get("/api/claims/pending")
    assert response.status_code == 503
    assert "not configured" in response.json()["detail"]


async def test_hosted_agent_can_send_nested_dates_and_timestamps(monkeypatch):
    monkeypatch.setenv("AZURE_AI_PROJECT_ENDPOINT", "https://test.services.ai.azure.com/api/projects/test")

    class TestCredential:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

        async def get_token(self, _):
            return SimpleNamespace(token="test-token")

    def handle_request(request):
        payload = json.loads(request.content)
        assert request.url.path.endswith("/endpoint/protocols/invocations")
        assert payload["operation"] == "evidence"
        assert payload["context"] == {
            "profile": {"date_of_birth": "1980-01-02"},
            "metrics": {"collection_timestamp": "2026-12-21T12:00:00+00:00"},
        }
        return httpx.Response(200, json={"result": {"risk_indicators": [], "summary": "No indicators"}})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handle_request))
    monkeypatch.setattr(foundry_invoker.httpx, "AsyncClient", lambda **_: client)
    monkeypatch.setattr(foundry_invoker, "DefaultAzureCredential", TestCredential)
    result = await foundry_invoker.FoundryAgentInvoker().invoke_agent(
        "health_data_analysis",
        "Analyze synthetic evidence",
        {"profile": {"date_of_birth": date(1980, 1, 2)},
         "metrics": {"collection_timestamp": datetime(2026, 12, 21, 12, tzinfo=timezone.utc)}},
    )
    assert result.success
    assert result.parsed_output["summary"] == "No indicators"
