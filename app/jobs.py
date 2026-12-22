import json
import os
from typing import Literal
from uuid import uuid4

from azure.identity.aio import DefaultAzureCredential
from azure.servicebus import ServiceBusMessage
from azure.servicebus.aio import ServiceBusClient
from pydantic import BaseModel, Field

QUEUE = "document-jobs"


class DocumentJob(BaseModel):
    id: str = Field(pattern=r"^[0-9a-f]{32}$")
    case_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")
    action: Literal["extract", "analyze", "process"]
    sections: list[str] | None = None


def new_job(case_id: str, action: Literal["extract", "analyze", "process"],
            sections: list[str] | None = None) -> DocumentJob:
    return DocumentJob(id=uuid4().hex, case_id=case_id, action=action, sections=sections)


def namespace() -> str:
    return os.getenv("AZURE_SERVICEBUS_NAMESPACE", "")


async def enqueue(job: DocumentJob) -> None:
    async with DefaultAzureCredential() as credential:
        async with ServiceBusClient(namespace(), credential) as client:
            async with client.get_queue_sender(QUEUE) as sender:
                await sender.send_messages(ServiceBusMessage(
                    job.model_dump_json(), message_id=job.id, session_id=job.case_id,
                    content_type="application/json",
                ))


def decode_job(message) -> DocumentJob:
    return DocumentJob.model_validate(json.loads(b"".join(message.body)))
