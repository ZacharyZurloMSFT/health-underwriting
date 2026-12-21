"""Read-only retrieval over the synthetic policy corpus in Foundry IQ."""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from functools import lru_cache

import httpx
from azure.identity.aio import DefaultAzureCredential
from azure.core.exceptions import AzureError

API_VERSION = "2026-10-01"
POLICY_SOURCE = "synthetic-policies-health-underwriting"
POLICY_BASE = "policies-health-underwriting"


@dataclass(frozen=True)
class PolicyEvidence:
    context: str
    references: list[dict]

    def citations(self) -> list[dict[str, str]]:
        citations = []
        seen = set()
        for ref in self.references:
            if ref.get("type") != "file":
                continue
            snippet = (ref.get("sourceData") or {}).get("snippet")
            name = ref.get("docName")
            if not isinstance(snippet, str) or not isinstance(name, str) or not name:
                continue
            fields = {}
            for line in snippet.splitlines()[:12]:
                key, sep, value = line.partition(":")
                if sep and key in {"Title", "Policy ID", "Version"}:
                    fields.setdefault(key, value.strip())
            policy_id = fields.get("Policy ID") or name
            version = fields.get("Version", "")
            if (policy_id, version) in seen:
                continue
            seen.add((policy_id, version))
            citations.append({
                "policy_id": policy_id,
                "policy_name": fields.get("Title") or name,
                "version": version,
                "chunk_type": "policy excerpt",
                "source": "foundry_iq",
                "document_name": name,
                "excerpt": snippet[:2200],
            })
        return citations


class PolicyRetrievalError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def endpoint() -> str:
    value = os.getenv("FOUNDRY_IQ_ENDPOINT", "").rstrip("/")
    if value and not re.fullmatch(r"https://[a-z0-9-]+\.search\.windows\.net", value):
        raise ValueError("FOUNDRY_IQ_ENDPOINT must be a Foundry IQ service URL")
    return value


async def retrieve_policies(query: str) -> PolicyEvidence:
    # Send a policy question only; never send application context or extracted documents.
    if not query.strip() or len(query) > 1_000:
        raise ValueError("Policy query must be between 1 and 1,000 characters")
    uri = f"{endpoint()}/knowledgebases('{POLICY_BASE}')/retrieve"
    try:
        return await _retrieve(uri, query)
    except (AzureError, httpx.HTTPError, ValueError) as exc:
        raise PolicyRetrievalError(f"Policy retrieval failed: {type(exc).__name__}") from None


async def _retrieve(uri: str, query: str) -> PolicyEvidence:
    async with DefaultAzureCredential() as credential, httpx.AsyncClient(timeout=35) as client:
        token = await credential.get_token("https://search.azure.com/.default")
        response = await client.post(
            uri,
            params={"api-version": API_VERSION},
            headers={"Authorization": f"Bearer {token.token}"},
            json={
                "intents": [{"type": "semantic", "search": query}],
                "retrievalReasoningEffort": {"kind": "minimal"},
                "outputMode": "extractiveData",
                "maxOutputDocuments": 4,
                "maxRuntimeInSeconds": 30,
                "knowledgeSourceParams": [{
                    "kind": "file",
                    "knowledgeSourceName": POLICY_SOURCE,
                    "includeReferences": True,
                    "includeReferenceSourceData": True,
                    "failOnError": True,
                }],
            },
        )
        response.raise_for_status()
        body = response.json()
    references = body.get("references") or []
    if not references:
        return PolicyEvidence("", [])
    messages = body.get("response") or []
    context = json.dumps({"messages": messages, "references": references}, ensure_ascii=False)
    return PolicyEvidence(context, references)
