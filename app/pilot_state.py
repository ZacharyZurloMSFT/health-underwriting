"""Durable synthetic pilot state, scoped by case or Entra user."""
from __future__ import annotations

import json
import os
import re
import tempfile
from functools import lru_cache
from pathlib import Path

from azure.cosmos import CosmosClient
from azure.cosmos.exceptions import CosmosResourceNotFoundError
from azure.identity import DefaultAzureCredential

_KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}\Z")
_KINDS = {"conversation", "session"}


def _validate(kind: str, scope: str, item_id: str | None = None) -> None:
    if kind not in _KINDS or not _KEY.fullmatch(scope) or (item_id is not None and not _KEY.fullmatch(item_id)):
        raise ValueError("Invalid pilot state key")


@lru_cache(maxsize=1)
def _container(endpoint: str, database: str):
    client = CosmosClient(endpoint, credential=DefaultAzureCredential())
    return client.get_database_client(database).get_container_client("pilot_state")


class PilotState:
    def __init__(self, root: str):
        self.root = Path(root) / "pilot_state"
        endpoint = os.getenv("AZURE_COSMOS_ENDPOINT")
        self.container = (
            _container(endpoint, os.getenv("AZURE_COSMOS_DATABASE_NAME", "underwriting-agents"))
            if endpoint else None
        )
        if self.container is None and os.getenv("CONTAINER_APP_NAME"):
            raise RuntimeError("Pilot state requires Cosmos DB in Azure")

    def _path(self, kind: str, scope: str, item_id: str) -> Path:
        return self.root / kind / scope / f"{item_id}.json"

    def get(self, kind: str, scope: str, item_id: str) -> dict | None:
        _validate(kind, scope, item_id)
        if self.container is not None:
            try:
                return self.container.read_item(f"{kind}:{scope}:{item_id}", partition_key=f"{kind}:{scope}")["payload"]
            except CosmosResourceNotFoundError:
                return None
        try:
            return json.loads(self._path(kind, scope, item_id).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None

    def put(self, kind: str, scope: str, item_id: str, payload: dict) -> None:
        _validate(kind, scope, item_id)
        if self.container is not None:
            self.container.upsert_item({
                "id": f"{kind}:{scope}:{item_id}",
                "bucket": f"{kind}:{scope}",
                "kind": kind,
                "updated_at": payload.get("updated_at") or payload.get("created_at", ""),
                "ttl": 86_400 if kind == "session" else 2_592_000,
                "payload": payload,
            })
            return
        path = self._path(kind, scope, item_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as tmp:
            tmp_path = Path(tmp.name)
            try:
                json.dump(payload, tmp)
                tmp.close()
                tmp_path.replace(path)
            finally:
                tmp_path.unlink(missing_ok=True)

    def delete(self, kind: str, scope: str, item_id: str) -> bool:
        _validate(kind, scope, item_id)
        try:
            if self.container is not None:
                self.container.delete_item(f"{kind}:{scope}:{item_id}", partition_key=f"{kind}:{scope}")
            else:
                self._path(kind, scope, item_id).unlink()
        except (CosmosResourceNotFoundError, FileNotFoundError):
            return False
        return True

    def list(self, kind: str, scope: str | None = None, limit: int = 50) -> list[dict]:
        _validate(kind, scope or "all")
        if self.container is not None:
            params = [{"name": "@kind", "value": kind}, {"name": "@limit", "value": limit}]
            query = "SELECT TOP @limit VALUE c.payload FROM c WHERE c.kind=@kind"
            if scope is not None:
                query += " AND c.bucket=@bucket"
                params.append({"name": "@bucket", "value": f"{kind}:{scope}"})
            query += " ORDER BY c.updated_at DESC"
            options = {"partition_key": f"{kind}:{scope}"} if scope else {"enable_cross_partition_query": True}
            return list(self.container.query_items(query, parameters=params, **options))
        base = self.root / kind
        paths = (base / scope).glob("*.json") if scope else base.glob("*/*.json")
        rows = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
        return sorted(rows, key=lambda row: row.get("updated_at") or row.get("created_at", ""), reverse=True)[:limit]
