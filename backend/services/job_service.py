import asyncio
from pathlib import Path
from typing import Dict, List, Tuple
import uuid

from fastapi import UploadFile

from backend.core.bill_parser import process_pdf
from backend.endpoints.schemas import JobResponse, ClassifyPdfResponse
from backend.core.config import DIRECTORY, _process_pool_executor

# runs the process_file function in a separate process 
async def run_ocr_pipeline(pdfs: list[UploadFile]):
    # TODO: replace list of files with keys for fetching from object storage
    file_data_list: List[Tuple[str, bytes | None]] = []

    for file in pdfs:
        pdf_name = Path(file.filename).name if file.filename else f"unknown{uuid.uuid4()}"
        if not pdf_name.lower().endswith('.pdf') or file.content_type != "application/pdf":
            file_content = None
        else:
            file_content = await file.read()

        file_data_list.append((pdf_name, file_content))

    event_loop = asyncio.get_event_loop()
    result = await event_loop.run_in_executor(_process_pool_executor, create_job_service, file_data_list)
    return result


def create_job_service(file_data_list: List[Tuple[str, bytes | None]]) -> JobResponse:
    resp: Dict[str, ClassifyPdfResponse] = {}
    
    for pdf_name, file_content in file_data_list:
        if file_content is None:
            resp[pdf_name] = ClassifyPdfResponse(error=True, error_message="Invalid file content")
            continue
        
        # ignore already existing files for now (mock object storage with local directory)
        complete_path = Path(DIRECTORY) / pdf_name
        if complete_path.exists():
            resp[pdf_name] = ClassifyPdfResponse(error=True, error_message="File already exists")
            continue

        with open(complete_path, "wb") as f:
            f.write(file_content)

        res = process_file(complete_path)
        resp[pdf_name] = res

    return JobResponse(data=resp)

def process_file(path: Path) -> ClassifyPdfResponse:
    try:
        res = process_pdf(path)
        
        assert isinstance(res, dict), "Expected dict from process_pdf when pages=None"
        return ClassifyPdfResponse(error=False, info=res)
    except Exception as e:
        path.unlink(missing_ok=True)
        return ClassifyPdfResponse(error=True, error_message=f"Processing failed: {str(e)}")
