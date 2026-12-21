"""Fail-closed evidence requirements for synthetic underwriting drafts."""
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
import json
import re

from app.storage import ApplicationMetadata


REQUIRED_FIELDS = {
    "ApplicantName": "Applicant name",
    "DateOfBirth": "Date of birth",
    "PolicyProduct": "Requested policy product",
    "CoverageAmount": "Requested coverage amount",
}
CONSENT_LABEL = "Verified applicant consent"
MISSING_VALUES = {"", "-", "n/a", "na", "unknown", "none", "not provided", "not found",
                  "not available", "not specified", "not stated", "not documented", "null"}


@dataclass(frozen=True)
class EvidenceGate:
    missing: tuple[str, ...]
    fingerprint: str | None = None

    @property
    def blocked(self) -> bool:
        return bool(self.missing)


def consent_page_fingerprint(case: ApplicationMetadata, filename: str, page_number: int) -> str | None:
    if not any(file.filename == filename for file in case.files):
        return None
    for page in case.markdown_pages or []:
        content = page.get("content") or page.get("markdown")
        if (page.get("page_number") == page_number and page.get("file") == filename
                and isinstance(content, str) and content.strip()):
            return sha256(content.encode()).hexdigest()
    return None


def _normalized_value(name: str, value: object) -> str | None:
    if name == "CoverageAmount" and type(value) in {int, float}:
        value = str(value)
    if not isinstance(value, str):
        return None
    value = " ".join(value.split())
    if value.casefold().strip(".") in MISSING_VALUES:
        return None
    if name == "DateOfBirth":
        try:
            birth = date.fromisoformat(value)
        except ValueError:
            return None
        return birth.isoformat() if birth < date.today() else None
    if name == "CoverageAmount":
        match = re.fullmatch(r"(?:[A-Z]{3}\s*)?[$€£]?\s*(\d[\d,]*(?:\.\d{1,2})?)(?:\s*[A-Z]{3})?", value)
        if not match or not any(ch in "123456789" for ch in match[1]):
            return None
    return value.casefold()


def assess_evidence(case: ApplicationMetadata) -> EvidenceGate:
    receipt = case.underwriting_consent or {}
    synthetic = receipt.get("source") == "synthetic_applicant_session" and not case.files
    verified_consent = False
    if synthetic:
        verified_consent = bool(receipt.get("verified_at"))
    elif receipt.get("source") == "document_review":
        page = consent_page_fingerprint(case, receipt.get("filename", ""), receipt.get("page_number", 0))
        verified_consent = bool(page and page == receipt.get("page_fingerprint") and receipt.get("reviewer_id"))

    missing = [] if verified_consent else [CONSENT_LABEL]
    if case.processing_status in {"analyzing", "extracting"}:
        missing.append("Completed document processing")
    evidence: dict[str, str] = {}
    fields = case.extracted_fields or {}
    filenames = {file.filename for file in case.files}
    for name, label in REQUIRED_FIELDS.items():
        if synthetic:
            key = {"PolicyProduct": "policy_type", "CoverageAmount": "coverage_amount"}.get(name, name)
            values = {_normalized_value(name, fields.get(key))}
        else:
            values = {
                _normalized_value(name, field.get("value"))
                for field in fields.values()
                if isinstance(field, dict) and field.get("field_name") == name
                and field.get("source_file") in filenames
                and type(field.get("confidence")) in {int, float}
                and 0.8 <= field["confidence"] <= 1
            }
        values.discard(None)
        if len(values) != 1:
            missing.append(label)
        else:
            evidence[name] = values.pop()
    if missing:
        return EvidenceGate(tuple(missing))
    payload = json.dumps({"case": case.id, "consent": receipt, "fields": evidence}, sort_keys=True)
    return EvidenceGate((), sha256(payload.encode()).hexdigest())


def held_draft(gate: EvidenceGate) -> dict:
    return {
        "parsed": {
            "disposition": "request_information",
            "overall_risk_level": "Not assessed",
            "overall_rationale": "Risk assessment is on hold until the required evidence is verified.",
            "findings": [],
            "premium_recommendation": {"base_decision": "Request more information", "loading_percentage": "Not assessed"},
            "underwriting_action": "Request more information before assessing risk, pricing, or eligibility.",
            "data_gaps": list(gate.missing),
        },
    }


def current_draft(case: ApplicationMetadata, gate: EvidenceGate) -> dict | None:
    if case.persona != "underwriting":
        return case.risk_analysis
    if gate.blocked:
        return held_draft(gate) if case.status == "completed" or case.risk_analysis else None
    if case.risk_analysis and case.risk_analysis.get("evidence_fingerprint") == gate.fingerprint:
        return case.risk_analysis
    return None
