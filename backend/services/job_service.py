import asyncio
from pathlib import Path
from typing import Dict
import uuid

from fastapi import UploadFile

from backend.core.bill_parser import process_pdf
from backend.endpoints.schemas import ProcessPdfResponse, ProcessJobResponse
from backend.core.config import DIRECTORY

async def create_job_service(files: list[UploadFile]) -> ProcessJobResponse:
    resp: Dict[str, ProcessPdfResponse] = {}
    for file in files:
        pdf_name = Path(file.filename).name if file.filename else f"unknown{uuid.uuid4()}"
        if file.content_type != "application/pdf" or "unknown" in pdf_name:
            resp[pdf_name] = ProcessPdfResponse(error=True, data="invalid file type")
            continue
        
        # ignore already existing files for now (mock object storage with local directory)
        complete_path = Path(DIRECTORY) / pdf_name
        if complete_path.exists():
            resp[pdf_name] = ProcessPdfResponse(error=True, data="file already exists")
            continue

        with open(complete_path, "wb") as f:
            while chunk := await file.read(1024 * 1024):
                f.write(chunk)

        await file.close()
        res = await asyncio.to_thread(process_file, complete_path)
        resp[pdf_name] = res

    return ProcessJobResponse(resp)

def process_file(path: Path) -> ProcessPdfResponse:
    try:
        res = process_pdf(path)
        return ProcessPdfResponse(error=False, data=res)
    except Exception as e:
        return ProcessPdfResponse(error=True, data=str(e))
