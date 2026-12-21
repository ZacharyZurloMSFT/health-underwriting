import json

from fastapi.testclient import TestClient
import pytest

import api_server
from app import processing
from app.storage import ApplicationMetadata, StoredFile
from app.underwriting_evidence import assess_evidence


@pytest.fixture
def case():
    return ApplicationMetadata(
        id="synthetic-case", created_at="2026-01-01", external_reference=None,
        status="completed", persona="underwriting", files=[StoredFile("test.pdf", "/private/test.pdf")],
        markdown_pages=[{"file": "test.pdf", "page_number": 1, "markdown": "Synthetic test evidence"}],
        llm_outputs={"application_summary": {"customer_profile": {"parsed": {"full_name": "Invented Name"}}}},
        risk_analysis={"parsed": {"underwriting_action": "Approved"}},
        agent_execution={"orchestrator_output": {"final_decision": {"approved": True}}},
    )


@pytest.fixture
def client(case, monkeypatch):
    monkeypatch.setenv("INSUREAI_LOCAL_DEMO", "true")
    monkeypatch.delenv("CONTAINER_APP_NAME", raising=False)
    monkeypatch.setattr(api_server, "load_application", lambda *_: case)
    monkeypatch.setattr(api_server, "save_application_metadata", lambda *_: None)
    return TestClient(api_server.app, client=("127.0.0.1", 9001))


def test_incomplete_evidence_replaces_stale_approval_and_blocks_approval(client, monkeypatch):
    def fail(*_, **__):
        pytest.fail("No rating model should run on incomplete evidence")

    monkeypatch.setattr(processing, "run_risk_analysis", fail)
    base = "/api/applications/synthetic-case"
    detail = client.get(base).json()
    assert detail["evidence_gate"]["blocked"]
    assert "Verified applicant consent" in detail["evidence_gate"]["missing"]
    assert "Applicant name" in detail["evidence_gate"]["missing"]
    assert detail["agent_execution"] is None
    held = detail["risk_analysis"]
    assert held["parsed"]["disposition"] == "request_information"
    assert held["parsed"]["premium_recommendation"]["loading_percentage"] == "Not assessed"
    assert client.get(base + "/risk-analysis").json()["risk_analysis"] == held
    assert client.post(base + "/risk-analysis").json()["execution_mode"] == "evidence_gate"
    stream = client.get(base + "/risk-analysis-stream").text
    assert stream.startswith("event: result\n")
    assert json.loads(stream.split("data: ", 1)[1])["execution_records"] == []
    review = {"draft_id": detail["draft_fingerprint"], "rationale": "Synthetic intake check"}
    assert client.post(base + "/review", json={**review, "disposition": "approve_draft"}).status_code == 409
    assert client.post(base + "/review", json={**review, "disposition": "request_information"}).status_code == 200


def test_source_consent_and_complete_evidence_allow_a_fresh_draft(client, case, monkeypatch):
    case.markdown_pages[0]["markdown"] = "Synthetic applicant explicitly signed this consent."
    values = {
        "ApplicantName": "Synthetic Applicant", "DateOfBirth": "1980-01-02",
        "PolicyProduct": "Term Life", "CoverageAmount": "$100,000",
    }
    case.extracted_fields = {
        field: {"field_name": field, "source_file": "test.pdf", "value": value, "confidence": 0.95}
        for field, value in values.items()
    }
    base = "/api/applications/synthetic-case"
    proof = {"filename": "test.pdf", "page_number": 1, "affirmative_consent_reviewed": True}
    assert client.put(base + "/verified-consent", json={**proof, "affirmative_consent_reviewed": False}).status_code == 422
    assert client.put(base + "/verified-consent", json={**proof, "page_number": 2}).status_code == 422
    confirmed = client.put(base + "/verified-consent", json=proof).json()
    assert not confirmed["evidence_gate"]["blocked"]
    assert confirmed["risk_analysis"] is None  # Existing unversioned approval stays hidden.

    monkeypatch.setenv("AGENT_EXECUTION_ENABLED", "false")
    monkeypatch.setattr(processing, "run_risk_analysis", lambda *_, **__: {"parsed": {"underwriting_action": "New draft"}})
    assert client.post(base + "/risk-analysis").json()["execution_mode"] == "legacy"
    assert client.get(base).json()["risk_analysis"]["parsed"]["underwriting_action"] == "New draft"
    case.markdown_pages[0]["markdown"] += " New page content."
    assert assess_evidence(case).blocked
    assert client.get(base).json()["risk_analysis"]["parsed"]["disposition"] == "request_information"


def test_missing_or_uncertain_structured_evidence_counts_as_missing(case):
    case.extracted_fields = {
        "name": {"field_name": "ApplicantName", "source_file": "test.pdf", "value": "Not provided.", "confidence": 0.99},
        "birth": {"field_name": "DateOfBirth", "source_file": "test.pdf", "value": "1980-01-02", "confidence": 0.5},
        "product": {"field_name": "PolicyProduct", "source_file": "unknown.pdf", "value": "Term life", "confidence": 0.99},
        "limit": {"field_name": "CoverageAmount", "source_file": "test.pdf", "value": "$0", "confidence": 0.99},
    }
    assert set(assess_evidence(case).missing) == {
        "Verified applicant consent", "Applicant name", "Date of birth",
        "Requested policy product", "Requested coverage amount",
    }
