import os
from io import BytesIO
import asyncio
from typing import Dict, List, Tuple
from uuid import UUID
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import json
from pathlib import Path

from backend.config import get_s3_client, lock, _process_pool_executor
from backend.repository.config import get_db_session
from backend.repository.parsed_bills_repository import ParsedBillsRepository
from backend.endpoints.schemas import ParseBillsRequest, ParseBillsResponse, ParsedBillData, JobBillInfo
from backend.models.helpers import determine_bill_schema
from backend.core.bill_parser import process_pdf
from backend.config import MODEL, get_openai_client
from backend.models.bill_keywords import UtilityType
from backend.db_models.parsed_bills import ParsedBills

async def parse_bill_service(job_id: str, jobs: List[ParseBillsRequest]) -> ParseBillsResponse:
    """
    Service to prepare and process bill parsing requests
    
    Args:
        jobs: List of ParseBillsRequest containing the PDF name and the IDs of the parsed bills to process for that PDF.

    Returns:
        ParseBillsResponse: Response containing the parsed bill data or error messages.
    """
    data: Dict[str, Dict[str, ParsedBillData] | str] = defaultdict(dict)
    errors: Dict[str, ParsedBillData] = {}
    pdf_metadata: Dict[str, Tuple[bytes, List[ParsedBills]]] = {} # pdf_name -> (pdf_bytes, parsed_bill_entries)
    async def fetch_pdf_data(pdf_name: str, parsed_bill_ids: List[UUID], s3_client):
        """
        Fetch PDF data from S3 and corresponding parsed bill entries from the database.
        """
        with BytesIO() as bytes:
            object_key = f"{job_id}/{pdf_name}"

            try:
                await s3_client.download_fileobj(
                    Bucket="sdp13-test",
                    Key=object_key,
                    Fileobj=bytes
                )
                bytes.seek(0)

                # fetch db entries
                async with get_db_session() as session:
                    parsed_bills_repo = ParsedBillsRepository(session)
                    entries = await parsed_bills_repo.fetch_parsed_bills(parsed_bill_ids)
                    entries = list(entries)

                async with lock:
                    pdf_metadata[pdf_name] = (bytes.getvalue(), entries)
            except Exception as e:
                # TODO: logging
                print(f"Error fetching PDF data for {pdf_name}: {e}")
                errors[pdf_name] = ParsedBillData(
                    error=True,
                    error_message=str(e),
                    retryable=True,
                )

    # Concurrently fetch PDF data and parsed bill entries
    async with get_s3_client() as s3_client:
        await asyncio.gather(
            *(fetch_pdf_data(job.pdf_name, job.parsed_bill_ids, s3_client) for job in jobs)
        )

    event_loop = asyncio.get_event_loop()
    # Entities might not be picklable (keep that in mind in case this fails)
    pages_text: Dict = await event_loop.run_in_executor(_process_pool_executor, process_pdf_pages, pdf_metadata)

    """
    TODO:
    - pass pages_text to multithread (modify to use asyncio)
        - integrate DB into multithread function
    - implement error handling/logging for failed requests
    - make sure we return the correct response structure
    """
    # res = await multithread(jobs=pages_text)
    return ParseBillsResponse(data={}, errors=errors)

def process_pdf_pages(pdf_metadata: Dict[str, Tuple[bytes, List[ParsedBills]]]) -> Dict:
    """
    Processes PDFs based on their splits (runs in a child process)

    Args:
        pdf_metadata (Dict[str, Tuple[bytes, List[ParsedBills]]]): A dictionary mapping PDF names to their byte content and parsed bill entries.
        NOTE: entries are sorted by their splits.

    Returns:
        Dict[str, Dict[str, str]]: A dictionary mapping PDF names to their bill IDs and extracted text.
    """
    res: Dict[str, Dict[str, str]] = defaultdict(dict)
    for pdf_name, (bytes, entries) in pdf_metadata.items():
        for i, entry in enumerate(entries):

            # fetch text for this entries split
            pages_text = process_pdf(bytes, pages=(entry.page_start, entry.page_end))
            assert isinstance(pages_text, str), f"Expected string for pages_text, got {type(pages_text)}"

            res[pdf_name][f"Bill_{i}"] = pages_text

    return res

async def multithread(jobs: List[ParseBillsRequest]) -> ParseBillsResponse:
    """
    using multithreading, this code sends multiple requests to OpenAPI
    to parse bills concurrently.

    input: jobs to process (subject to change based on implementation) 

    Args:
        jobs: dict of bill types to list of pdf names (subject to change)
    
    Returns:
        parsed bills as dict of bill types to dict of pdf names to parsed data (subject to change)
    
    TODO:
        - implement error handling for failed requests
    """
    res = defaultdict(dict)
    with ThreadPoolExecutor(max_workers=10) as ex:
        futures = []
        future_to_metadata = {}

        for file_name, file_info in jobs.items():
            for bill_id, bill_data in file_info.items():
                splits = bill_data['split']
                bill_type = bill_data['bill_type'].lower()

                try:
                    bill_type_enum = UtilityType(bill_type)
                    bill_schema, bill_template = determine_bill_schema(bill_type_enum)
                except Exception as e:
                    # if we allow editing bill type, we can allow retry here.
                    res[file_name][bill_id] = ParsedBillData(error=True, error_message=str(e), retryable=False, bill_type=bill_type)
                    continue

                # fetch pdf (mock object storage with local directory)
                pdf_path = Path(os.path.join(DIRECTORY, file_name))

                # extract text using the splits (maybe in the future use a cache?)
                text = process_pdf(pdf_path, pages=splits)

                future = ex.submit(parse_bill, text, bill_schema, bill_template)
                future_to_metadata[future] = (file_name, bill_id, bill_type)
                futures.append(future)
        
        for f in as_completed(futures):
            file_name, bill_id, bill_type_str = future_to_metadata[f]
            try:
                parsedBill = f.result()

                res[file_name][bill_id] = ParsedBillData(error=False, retryable=False, bill_type=bill_type_str, parsed_bill=parsedBill)
            except Exception as e:
                res[file_name][bill_id] = ParsedBillData(error=True, error_message=str(e), retryable=True, bill_type=bill_type_str)

    return ParseBillsResponse(data=res)

def parse_bill(text, bill_schema, template):
    """
    Sends request to OpenAI to parse bill depending on Bill type.

    Args:
        text: extracted text from bill
        bill_schema: BaseModel schema for bill type
        template: prompt template for bill type

    Returns:
        parsed bill data as per schema

    TODO: 
        - error handling for OpenAI request failures/refused responses
    """
    try:
        result = get_openai_client().responses.parse(
            model=MODEL,
            input=[
                {"role": "system", "content": template},
                {"role": "user", "content": text},
            ],
            text_format=bill_schema
        )
    except Exception as e:
        raise e
    
    # need to address refused responses here
    if result.output_parsed is None:
        raise Exception("Failed to parse bill")

    return json.loads(result.output_parsed.json())   
