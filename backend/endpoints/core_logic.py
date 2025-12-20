import os
import uuid as uuid4
from pathlib import Path
from typing import Dict

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, Response

from backend.core.bill_parser import process_pdf, multithread
from backend.endpoints.schemas import ProcessPdfResponse, ProcessJobResponse, ParseBillResponse
from backend.core.config import DIRECTORY

app = FastAPI()

@app.get("/pdf/{pdf_name}")
def get_pdf(pdf_name: str):
    """
    retrieves a pdf from mock object storage (local directory)

    TODO:
        - replace with real object storage retrieval
    """
    file_path = Path(os.path.join(DIRECTORY, pdf_name))
    if file_path.exists():
        return FileResponse(path=file_path, filename=pdf_name, media_type='application/pdf', status_code=200)
    raise HTTPException(status_code=404, detail=f"File {pdf_name} not found")

@app.post("/job", response_model=ProcessJobResponse, status_code=207)
def create_job(files: list[UploadFile] = File(...)):
    """
    responsible for creating a new job upon pdfs being uploaded.
    We are not yet storing any job info; that is after LLM parsing.

    Returns:
        JSON response with
        - each name of the uploaded pdf (as key)
        - value containing proposed page splits for that pdf
            and billtype for each split
    """
    resp: Dict[str, ProcessPdfResponse] = {}
    for file in files:
        pdf_name = Path(file.filename).name if file.filename else f"unknown{uuid4.uuid4()}"
        if file.content_type != "application/pdf" or "unknown" in pdf_name:
            resp[pdf_name] = ProcessPdfResponse(error=True, data="invalid file type")
            continue
        
        # ignore already existing files for now (mock object storage with local directory)
        complete_path = Path(DIRECTORY) / pdf_name
        if complete_path.exists():
            resp[pdf_name] = ProcessPdfResponse(error=True, data="file already exists")
            continue

        with open(complete_path, "wb") as f:
            while chunk := file.file.read(1024 * 1024):
                f.write(chunk)

        res = process_file(complete_path)
        resp[pdf_name] = res
        file.file.close()

    return ProcessJobResponse(resp)

def process_file(path: Path) -> ProcessPdfResponse:
    try:
        res = process_pdf(path)
        return ProcessPdfResponse(error=False, data=res)
    except Exception as e:
        return ProcessPdfResponse(error=True, data=str(e))

@app.post("/parse", response_model=ParseBillResponse, status_code=207)
async def parse_bills(req: Dict) -> ParseBillResponse:
    """
    Args:
        req (ParseBillRequest): Request containing files to be parsed.
    
    Returns:
        ParseBillResponse: Response containing parsed data or error message.
    """
    try: 
        res: ParseBillResponse = await multithread(req)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/pdf/{pdf_name}")
def delete_pdf(pdf_name: str):
    """
    deletes a pdf from mock object storage (local directory for now)

    TODO:
        - replace with real object storage deletion
    """
    file_path = Path(DIRECTORY) / pdf_name
    if file_path.exists():
        file_path.unlink()
    
    return Response(status_code=204)
  