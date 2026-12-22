"""Invoke app-owned hosted agents through the GA Foundry endpoint."""
from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from functools import lru_cache
from time import monotonic
from typing import Any
from urllib.parse import urlsplit

import httpx
from azure.identity.aio import DefaultAzureCredential
from azure.core.exceptions import AzureError
from fastapi.encoders import jsonable_encoder

logger = logging.getLogger("underwriting_assistant.foundry_invoker")


@dataclass
class AgentInvocationResult:
    success: bool
    response: str = ""
    parsed_output: dict[str, Any] = field(default_factory=dict)
    execution_time_ms: float = 0
    token_usage: dict[str, int] = field(default_factory=dict)
    tools_executed: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None


class FoundryAgentInvoker:
    destinations = {
        "health_data_analysis": ("evidence-health-underwriting", "evidence"),
        "communication": ("policy-assistant-health-underwriting", "communication"),
    }
    hosted_agent_names = tuple(name for name, _ in destinations.values())

    def __init__(self) -> None:
        self.project_endpoint = os.getenv("AZURE_AI_PROJECT_ENDPOINT", "").rstrip("/")
        self.model_deployment = os.getenv("AZURE_OPENAI_MODEL_NAME", "gpt-6-luna")
        if self.project_endpoint:
            endpoint = urlsplit(self.project_endpoint)
            if (endpoint.scheme != "https" or not endpoint.netloc.endswith(".services.ai.azure.com")
                or endpoint.username or endpoint.password or endpoint.query or endpoint.fragment
                or len(endpoint.path.split("/")) != 4
                or not endpoint.path.startswith("/api/projects/")):
                raise ValueError("Expected a new Foundry project endpoint")

    async def invoke_agent(
        self, agent_name: str, prompt: str, context: dict[str, Any] | None = None,
    ) -> AgentInvocationResult:
        if agent_name not in self.destinations or not self.project_endpoint:
            return AgentInvocationResult(False, error="Hosted agent endpoint is not configured for this step")
        name, operation = self.destinations[agent_name]
        endpoint = f"{self.project_endpoint}/agents/{name}/endpoint/protocols/invocations"
        started = monotonic()
        try:
            payload = jsonable_encoder({"operation": operation, "prompt": prompt, "context": context or {}})
        except (TypeError, ValueError) as exc:
            logger.warning("Hosted agent input serialization failed: agent=%s error=%s", name, type(exc).__name__)
            return AgentInvocationResult(False, error="Hosted agent input could not be serialized")
        try:
            async with DefaultAzureCredential() as credential, httpx.AsyncClient(timeout=95) as client:
                token = await credential.get_token("https://ai.azure.com/.default")
                response = await client.post(
                    endpoint, params={"api-version": "v1"},
                    headers={"Authorization": f"Bearer {token.token}"},
                    json=payload,
                )
                response.raise_for_status()
                envelope = response.json()
                parsed = envelope["result"]
                if not isinstance(parsed, dict):
                    raise ValueError("Expected an object")
        except (AzureError, httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            status = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else type(exc).__name__
            logger.warning("Hosted agent invocation failed: agent=%s status=%s", name, status)
            return AgentInvocationResult(False, error=f"Hosted agent returned {status}")
        return AgentInvocationResult(
            True, response=json.dumps(parsed), parsed_output=parsed,
            execution_time_ms=(monotonic() - started) * 1000,
            token_usage=envelope.get("usage") or {},
        )


@lru_cache(maxsize=1)
def get_foundry_invoker() -> FoundryAgentInvoker:
    return FoundryAgentInvoker()
