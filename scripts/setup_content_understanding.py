"""Configure deployment defaults for GA Content Understanding."""
import os

import httpx
from azure.identity import DefaultAzureCredential

from app.config import load_settings
from app.content_understanding_client import create_or_update_custom_analyzer


def main() -> None:
    settings = load_settings().content_understanding
    if not settings.endpoint or not settings.completion_deployment or not settings.embedding_deployment:
        raise ValueError("Set the Content Understanding endpoint and both deployment names")
    if settings.api_version != "2025-11-01":
        raise ValueError("This deployment script targets the Content Understanding GA API")
    with DefaultAzureCredential() as credential:
        token = credential.get_token("https://cognitiveservices.azure.com/.default")
        response = httpx.patch(
            f"{settings.endpoint}/contentunderstanding/defaults",
            params={"api-version": settings.api_version},
            headers={"Authorization": f"Bearer {token.token}"},
            json={"modelDeployments": {
                os.getenv("AZURE_CONTENT_UNDERSTANDING_MODEL_NAME", "gpt-5.2"): settings.completion_deployment,
                "text-embedding-3-large": settings.embedding_deployment,
                "prebuilt-analyzer-completion": settings.completion_deployment,
                "prebuilt-analyzer-completion-mini": settings.completion_deployment,
                "prebuilt-analyzer-embedding": settings.embedding_deployment,
            }},
            timeout=30,
        )
        response.raise_for_status()
    for persona, analyzer in (
        ("underwriting", "underwritingEvidenceV1"),
        ("life_health_claims", "lifeHealthClaimsEvidenceV1"),
    ):
        create_or_update_custom_analyzer(settings, analyzer, persona_id=persona, force_recreate=False)
    print("Configured Content Understanding deployment defaults and versioned document analyzers.")


if __name__ == "__main__":
    main()
