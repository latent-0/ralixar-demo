from datetime import timedelta
from typing import Any, Dict
from temporalio import activity, workflow
from app.ocr.factory import OCRProviderFactory


@activity.defn
async def extract_ocr_activity(input_data: Dict[str, Any]) -> Dict[str, Any]:
    file_path = input_data.get("file_path", "")
    provider_name = input_data.get("provider", "mock")

    provider = OCRProviderFactory.get_provider(provider_name)
    result = await provider.extract_text(file_path)

    return {
        "provider": result.provider,
        "total_pages": result.total_pages,
        "average_confidence": result.average_confidence,
        "status": "COMPLETED",
    }


@workflow.defn
class DocumentOCRWorkflow:
    @workflow.run
    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        workflow.logger.info(f"Starting DocumentOCRWorkflow for {input_data.get('document_id')}")

        ocr_result = await workflow.execute_activity(
            extract_ocr_activity,
            input_data,
            start_to_close_timeout=timedelta(minutes=5),
        )

        return {
            "document_id": input_data.get("document_id"),
            "ocr_result": ocr_result,
            "workflow_status": "COMPLETED",
        }
