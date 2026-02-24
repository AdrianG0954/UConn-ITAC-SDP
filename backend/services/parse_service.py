import json
import asyncio
from uuid import UUID
from io import BytesIO
from typing import Dict, List, Tuple
from collections import defaultdict

from backend.config import get_s3_client, _process_pool_executor
from backend.repository.config import get_db_session
from backend.repository.bills_repository import BillsRepository
from backend.endpoints.schemas import ParseBillsRequest, ParseBillsResponse, ParsedBillData, ParsePdfResult
from backend.models.helpers import determine_bill_schema
from backend.core.bill_parser import process_pdf
from backend.config import MODEL, get_openai_client
from backend.db_models.bills import Bills, BillStatusEnum
from backend.db_models.jobs import Jobs, JobStatusEnum
from backend.models.bill_keywords import UtilityType
from backend.services.helpers import update_parsed_bill, update_job, get_image_object
from backend.models.schemas import make_result_schema
from backend.repository.config import get_db_session

from uuid import UUID

async def parse_service(job_id: UUID, jobs: List[ParseBillsRequest]) -> ParseBillsResponse:
    """
    Service to prepare and process bill parsing requests
    
    Args:
        jobs: List of ParseBillsRequest containing the PDF name and the IDs of the parsed bills to process for that PDF.

    Returns:
        ParseBillsResponse: Response containing the parsed bill data or error messages.
    """
    data: Dict[str, ParsePdfResult] = {}
    pdf_metadata: Dict[str, Tuple[bytes, List[Bills]]] = {} # pdf_name -> (pdf_bytes, parsed_bill_entries)

    async def fetch_pdf_data(image_id: UUID, parsed_bill_ids: List[UUID], s3_client):
        """
        Fetch PDF data from S3 and corresponding parsed bill entries from the database.
        """
        # TODO: should we fetch from the db instead of passing pdf names?
        image_object = await get_image_object(image_id)
        pdf_name = image_object.pdf_name

        with BytesIO() as buffer:
            try:
                await s3_client.download_fileobj(
                    Bucket="sdp13-test",
                    Key=f"{job_id}/{pdf_name}",
                    Fileobj=buffer
                )
                buffer.seek(0)

                async with get_db_session() as session:
                    parsed_bills_repo = BillsRepository(session)
                    entries = await parsed_bills_repo.fetch_bills(job_id, parsed_bill_ids)

                entries = list(entries)
                if not entries:
                    raise ValueError(f"No parsed bill entries found for {pdf_name} with job_id {job_id}")

                pdf_metadata[pdf_name] = (buffer.getvalue(), entries)
            except Exception as e:
                # TODO: logging
                print(f"Error fetching PDF data for {pdf_name}: {e}")
                data[pdf_name] = ParsePdfResult(
                    error=True,
                    error_message=str(e),
                    retryable=True,
                    bills={}
                )

    # Concurrently fetch PDF data and parsed bill entries
    async with get_s3_client() as s3_client:
        await asyncio.gather(
            *(fetch_pdf_data(job.image_id, job.parsed_bill_ids, s3_client) for job in jobs)
        )

    if not pdf_metadata:
        return ParseBillsResponse(data=data)

    event_loop = asyncio.get_event_loop()
    pages_text: Dict = await event_loop.run_in_executor(_process_pool_executor, process_pdf_pages, pdf_metadata)

    resp = await parse_pdfs(job_id, pages_text)
    resp.data.update(data) # add any errors from the fetching stage

    return resp

def process_pdf_pages(pdf_metadata: Dict[str, Tuple[bytes, List[Bills]]]) -> Dict[str, Dict[str, Tuple]]:
    """
    Processes PDFs based on their splits (runs in a child process)

    Args:
        pdf_metadata (Dict[str, Tuple[bytes, List[Bills]]]): A dictionary mapping PDF names to their byte content and parsed bill entries.
        NOTE: entries are sorted by their splits.

    Returns:
        Dict[str, Dict[str, str]]: A dictionary mapping PDF names to their bill IDs and extracted text.
    """
    res: Dict[str, Dict[str, Tuple]] = defaultdict(dict)
    for pdf_name, (bytes, entries) in pdf_metadata.items():
        for i, entry in enumerate(entries):
            # fetch text for this entries split
            pages_text = process_pdf(bytes, pages=(entry.page_start, entry.page_end))
            assert isinstance(pages_text, str), f"Expected string for pages_text, got {type(pages_text)}"

            res[pdf_name][f"Bill_{i}"] = (pages_text, entry.id, entry.bill_type_enum, (entry.page_start, entry.page_end))

    return res

async def parse_pdfs(job_id: UUID, jobs: Dict[str, Dict[str, Tuple]]) -> ParseBillsResponse:
    """
    Sends PDF parsing requests for the specified jobs. (to open ai api)

    Args:
    - job_id (UUID): The ID of the job being processed.
    - jobs (Dict[str, Dict[str, str]]): A dictionary mapping PDF names to their bill IDs and extracted text.

    Returns:
    - ParseBillsResponse: The response containing the results of the parsing requests.
    """
    await update_job(job_id, Jobs(status=JobStatusEnum.PARSING))

    async def send_parse_request(
            pdf_name: str,
            parsed_bill_id: UUID,
            bill_id: str,
            text: str,
            bill_type_enum: UtilityType,
            page_split: Tuple[int, int]
        ) -> Tuple[str, str, ParsedBillData]:
        """
        Function that sends the parsing requests and updates relevant job and parsed bill status 
        """
        try:
            bill_schema, bill_template = determine_bill_schema(bill_type_enum)
            await update_parsed_bill(parsed_bill_id, BillStatusEnum.PARSING)
            res = await parse_bill(text, bill_schema, bill_template)
            await update_parsed_bill(parsed_bill_id, BillStatusEnum.AWAITING_CONFIRMATION, res)

            return (pdf_name, bill_id, ParsedBillData(
                error=False,
                retryable=False,
                bill_type=bill_type_enum,
                bill_splits=page_split,
                parsed_bill=res
            ))
        except Exception as e:
            await update_parsed_bill(parsed_bill_id=parsed_bill_id, status=BillStatusEnum.FAILED, bill_data=None)

            return (pdf_name, bill_id, ParsedBillData(
                error=True,
                error_message=str(e),
                retryable=True,
                bill_splits=page_split,
                bill_type=bill_type_enum
            ))

    tasks = []
    for pdf_name, bill_data in jobs.items():
        for bill_id, metadata in bill_data.items():
            text, parsed_bill_id, bill_type_enum, page_split = metadata
            tasks.append(send_parse_request(pdf_name, parsed_bill_id, bill_id, text, bill_type_enum, page_split))

    result = await asyncio.gather(*tasks)
    resp: Dict[str, ParsePdfResult] = {}
    for r in result:
        pdf_name, bill_id, bill_data = r
        if pdf_name not in resp:
            resp[pdf_name] = ParsePdfResult()
        resp[pdf_name].bills[bill_id] = bill_data

    # TODO: do we want to fail on partial successes?
    all_failed = all(bill_data.error 
                    for pdf_data in resp.values() 
                    for bill_data in pdf_data.bills.values()
                )
    await update_job(job_id, Jobs(status=JobStatusEnum.COMPLETE if not all_failed else JobStatusEnum.FAILED))
    return ParseBillsResponse(data=resp)

async def parse_bill(text, bill_schema, template):
    """
    Sends request to OpenAI to parse bill depending on Bill type.

    Args:
        text: extracted text from bill
        bill_schema: BaseModel schema for bill type
        template: prompt template for bill type

    Returns:
        parsed bill data as per schema
    """
    try:
        result = await get_openai_client().responses.parse(
            model=MODEL,
            input=[
                {"role": "system", "content": template},
                {"role": "user", "content": text},
            ],
            text_format=make_result_schema(bill_schema)
        )

        # Check if openAI refused to parse and output an error message
        output = result.output_parsed
        # NOTE: WE USE type: ignore because python wants an explicit type when accessing an instance variable
        #       but make_result_schema() dynamically creates a class which python doesn't like but it's better for
        #       scalability
        error = output.error # type: ignore
        if error:
            raise ValueError(error)
    except Exception as e:
        raise e

    return json.loads(output.data.json())  # type: ignore
