"""Process document jobs outside the API process."""
import asyncio
import logging

from azure.identity.aio import DefaultAzureCredential
from azure.servicebus import NEXT_AVAILABLE_SESSION
from azure.servicebus.aio import AutoLockRenewer, ServiceBusClient
from azure.servicebus.exceptions import OperationTimeoutError
from pydantic import ValidationError

from app.config import load_settings
from app.jobs import QUEUE, decode_job, namespace
from app.processing import run_content_understanding_for_files, run_underwriting_prompts
from app.storage import load_application, save_application_metadata
from app.storage_providers import StorageSettings, init_storage_provider

logger = logging.getLogger(__name__)


async def handle(job, delivery_count: int) -> bool:
    settings = load_settings()
    root = settings.app.storage_root
    case = await asyncio.to_thread(load_application, root, job.case_id)
    if case is None or case.processing_job_id != job.id or case.completed_job_id == job.id:
        return True

    try:
        if job.action in {"process", "extract"} and case.extracted_job_id != job.id:
            case = await asyncio.to_thread(run_content_understanding_for_files, settings, case)
            if not case.document_markdown:
                raise ValueError("No document evidence was extracted")
            case.extracted_job_id = job.id
            await asyncio.to_thread(save_application_metadata, root, case)
        if job.action in {"process", "analyze"}:
            case.processing_status = "analyzing"
            await asyncio.to_thread(save_application_metadata, root, case)
            case = await asyncio.to_thread(
                run_underwriting_prompts, settings, case, sections_to_run=job.sections,
            )
        case.completed_job_id = job.id
        case.processing_status = None
        case.processing_error = None
        await asyncio.to_thread(save_application_metadata, root, case)
        return True
    except Exception as exc:
        logger.warning("Document job failed (%s), delivery %s", type(exc).__name__, delivery_count)
        if delivery_count >= 5:
            case.processing_status = "error"
            case.processing_error = "Document processing failed; see the worker job status."
            await asyncio.to_thread(save_application_metadata, root, case)
        return False


async def main() -> None:
    if not namespace():
        raise RuntimeError("AZURE_SERVICEBUS_NAMESPACE must be configured")
    init_storage_provider(StorageSettings.from_env())
    async with DefaultAzureCredential() as credential, AutoLockRenewer(max_lock_renewal_duration=3600) as renewer:
        async with ServiceBusClient(namespace(), credential) as client:
            while True:
                try:
                    async with client.get_queue_receiver(
                        QUEUE, session_id=NEXT_AVAILABLE_SESSION, max_wait_time=15,
                        auto_lock_renewer=renewer,
                    ) as receiver:
                        async for message in receiver:
                            try:
                                job = decode_job(message)
                            except (ValidationError, ValueError):
                                await receiver.dead_letter_message(message, reason="InvalidJob")
                                continue
                            if await handle(job, message.delivery_count):
                                await receiver.complete_message(message)
                            elif message.delivery_count >= 5:
                                await receiver.dead_letter_message(message, reason="JobFailed")
                            else:
                                await receiver.abandon_message(message)
                except OperationTimeoutError:
                    await asyncio.sleep(1)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
