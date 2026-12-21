"""Seed the dedicated synthetic corpus and provision the GA knowledge base."""
from pathlib import Path

import httpx
from azure.identity import DefaultAzureCredential

from app.rag.foundry_iq import API_VERSION, POLICY_BASE, POLICY_SOURCE, endpoint


def main() -> None:
    source = Path(__file__).resolve().parents[1] / "prompts" / "synthetic-iq"
    documents = sorted(source.glob("*.txt"))
    if not documents or not endpoint():
        raise ValueError("Configure the Search endpoint and check the synthetic policy fixtures")
    with DefaultAzureCredential() as credential:
        token = credential.get_token("https://search.azure.com/.default")
        with httpx.Client(base_url=endpoint(), headers={"Authorization": f"Bearer {token.token}"},
                          params={"api-version": API_VERSION}, timeout=60) as search:
            source_response = search.put(f"/knowledgesources('{POLICY_SOURCE}')", json={
                "name": POLICY_SOURCE,
                "kind": "file",
                "fileParameters": {"ingestionParameters": {"contentExtractionMode": "minimal"}},
            })
            source_response.raise_for_status()
            files = f"/knowledgesources('{POLICY_SOURCE}')/files"
            current = search.get(files)
            current.raise_for_status()
            indexed = {entry["fileName"] for entry in current.json().get("value", [])}
            for doc in documents:
                if doc.name in indexed:
                    continue
                search.post(files, files={
                    "metadata": (None, '{}', "application/json"),
                    "content": (doc.name, doc.read_bytes(), "text/plain"),
                }).raise_for_status()
            search.put(f"/knowledgebases('{POLICY_BASE}')", json={
                "name": POLICY_BASE,
                "knowledgeSources": [{"name": POLICY_SOURCE}],
                "outputMode": "extractiveData",
                "retrievalReasoningEffort": {"kind": "minimal"},
            }).raise_for_status()
    print(f"Created {POLICY_BASE} with {len(documents)} synthetic policies.")


if __name__ == "__main__":
    main()
