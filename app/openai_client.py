from __future__ import annotations

from functools import lru_cache
from typing import Any

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import APIError, OpenAI

from .config import OpenAISettings


class OpenAIClientError(Exception):
    pass


@lru_cache(maxsize=8)
def _client(endpoint: str, key: str, entra: bool) -> OpenAI:
    auth = get_bearer_token_provider(
        DefaultAzureCredential(), "https://ai.azure.com/.default"
    ) if entra else key
    return OpenAI(base_url=f"{endpoint.rstrip('/')}/openai/v1/", api_key=auth, timeout=90)


def openai_client(settings: OpenAISettings) -> OpenAI:
    if not settings.endpoint:
        raise OpenAIClientError("AZURE_OPENAI_ENDPOINT is required")
    if not settings.use_azure_ad and not settings.api_key:
        raise OpenAIClientError("Configure Entra authentication or an Azure OpenAI API key")
    return _client(settings.endpoint, settings.api_key, settings.use_azure_ad)


def chat_completion(
    settings: OpenAISettings,
    messages: list[dict[str, str]],
    temperature: float = 0.0,
    max_tokens: int = 1200,
    deployment_override: str | None = None,
    model_override: str | None = None,
    *,
    json_schema: dict[str, Any] | None = None,
) -> dict[str, Any]:
    deployment = deployment_override or settings.deployment_name
    if not deployment:
        raise OpenAIClientError("AZURE_OPENAI_DEPLOYMENT_NAME is required")
    options: dict[str, Any] = {}
    if json_schema is not None:
        options["text"] = {"format": {
            "type": "json_schema",
            "name": "underwriting_result",
            "strict": True,
            "schema": json_schema,
        }}
    try:
        # Reasoning deployments don't all accept sampling parameters.
        response = openai_client(settings).responses.create(
            model=deployment,
            input=messages,
            max_output_tokens=max_tokens,
            store=False,
            **options,
        )
    except APIError as exc:
        raise OpenAIClientError(
            f"Azure OpenAI response failed: {getattr(exc, 'status_code', None) or type(exc).__name__}"
        ) from None
    if response.status != "completed" or not response.output_text:
        raise OpenAIClientError("Azure OpenAI returned no completed text response")
    usage = response.usage
    return {
        "content": response.output_text,
        "model": response.model or model_override or settings.model_name,
        "deployment": deployment,
        "usage": {
            "prompt_tokens": usage.input_tokens,
            "completion_tokens": usage.output_tokens,
            "total_tokens": usage.total_tokens,
        } if usage else {},
    }
