from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import Response, JSONResponse
from backend.core.bill_parser import process_pdf
from pathlib import Path
import os
import uuid as uuid4

BASE_DIR = Path(__file__).resolve().parent
DIRECTORY = BASE_DIR / "../../mock_object_storage"
app = FastAPI()

@app.post("/job")
def create_job(files: list[UploadFile] = File(...)):
    """
    Endpoint responsible for creating a new job upon pdfs being uploaded.
    We are not yet storing any job info, that is after LLM parsing.

    Returns:
        JSON response with
        - each name of the uploaded pdf (as key)
        - value containing proposed page splits for that pdf
            and billtype for each split
    """
    resp = {}
    for file in files:
        file_name = Path(file.filename).name if file.filename else f"unknown{uuid4.uuid4()}"   
        if file_name == "unknown" or file.content_type != "application/pdf":
            resp[file_name] = {"status": "invalid file"}
            continue
        
        # ignore already existing files for now (mock object storage with local directory)
        complete_path = os.path.join(DIRECTORY, file_name)
        if os.path.exists(complete_path):
            resp[file_name] = {"status": "already exists"}
            continue

        try:
            with open(complete_path, "wb") as f:
                while chunk := file.file.read(1024 * 1024):
                    f.write(chunk)

            # initial process of pdf.
            ayo = process_pdf(complete_path)
            resp[file_name] = ayo

        except Exception as e:
            # remove the file upon error
            if os.path.exists(complete_path):
                os.remove(complete_path)

            resp[file_name] = {"status": "processing error", "detail": str(e)}
        finally:
            file.file.close()

    return JSONResponse(content=resp, status_code=200)

@app.post("/llm")
async def parse_bill():
    pass

@app.get("/pdf/{pdf_name}")
async def get_pdf(pdf_name: str):
    pass
