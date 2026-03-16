import json
import asyncio
from uuid import UUID
from io import BytesIO
from typing import Dict, List, Tuple, Type
from collections import defaultdict

from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from backend.config import get_s3_client, _process_pool_executor, get_bucket_name
from backend.repository.bills_repository import BillsRepository
from backend.endpoints.schemas import ParseBillsRequest, ParseBillsResponse, ParsedBillData, ParsePdfResult
from backend.models.helpers import determine_bill_schema
from backend.core.bill_parser import process_pdf
from backend.config import MODEL, get_openai_client
from backend.repository.config import get_db_session
from backend.db_models.bills import Bills, BillStatusEnum
from backend.db_models.jobs import Jobs, JobStatusEnum
from backend.models.bill_keywords import UtilityType
from backend.services.helpers import update_bill, update_job, get_image_object
from backend.models.schemas import make_result_schema
from backend.repository.config import get_db_session


class ParseService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def parse(self, job_id: UUID, parse_requests: List[ParseBillsRequest]) -> ParseBillsResponse:
        """
        Service to prepare and process bill parsing requests
        
        Args:
            jobs: List of ParseBillsRequest containing the PDF name and the IDs of the parsed bills to process for that PDF.

        Returns:
            ParseBillsResponse: Response containing the parsed bill data or error messages.
        """
        data: Dict[UUID, ParsePdfResult] = {}
        pdf_metadata: Dict[UUID, Tuple[bytes, List[Bills]]] = {} 

        # fetch PDF data from object storage
        for parse_request in parse_requests:
            image_object = await get_image_object(self.db_session, parse_request.image_id)
            pdf_name = image_object.pdf_name
            with BytesIO() as buffer:
                try:
                    async with get_s3_client() as s3_client:
                        await s3_client.download_fileobj(
                            Bucket=get_bucket_name(),
                            Key=f"{job_id}/{pdf_name}",
                            Fileobj=buffer
                        )
                    buffer.seek(0)

                    parsed_bills_repo = BillsRepository(self.db_session)
                    entries = await parsed_bills_repo.get_bills(job_id, parse_request.bill_ids)

                    entries = list(entries)
                    if not entries:
                        raise ValueError(f"No parsed bill entries found for {pdf_name} with job_id {job_id}")

                    pdf_metadata[parse_request.image_id] = (buffer.getvalue(), entries)
                except Exception as e:
                    # TODO: logging
                    err = f"Error fetching PDF data for {pdf_name}: {str(e)}"
                    print(err)
                    data[parse_request.image_id] = ParsePdfResult(
                        error=True,
                        error_message=err,
                        retryable=True,
                        bills={}
                    ) 

        if not pdf_metadata:
            return ParseBillsResponse(
                job_id=job_id,
                data=data
            )


        # Grab text from PDFs
        event_loop = asyncio.get_event_loop()
        pages_text = await event_loop.run_in_executor(_process_pool_executor, process_pdf_pages, pdf_metadata)

        # Send parsing requests to external API
        resp = await self.parse_pdfs(job_id, pages_text)


        return ParseBillsResponse(
            job_id=job_id,
            data=resp.data
        )
    

    async def parse_pdfs(self, job_id: UUID, pdf_text: Dict[UUID, Dict[UUID, Tuple]]) -> ParseBillsResponse:
        """
        Sends PDF parsing requests for the specified jobs. (to open ai api)

        Args:
        - job_id (UUID): The ID of the job being processed.
        - pdf_text (Dict[str, Dict[str, str]]): A dictionary mapping Image ids to their bill IDs and extracted text.

        Returns:
        - ParseBillsResponse: The response containing the results of the parsing requests.
        """
        # to add when we have as-we-go updates
        # create a short-lived session to update job status
        # await update_job(self.db_session, job_id, Jobs(status=JobStatusEnum.PARSING))

        async def send_parse_request(
                image_id: UUID,
                bill_id: UUID,
                text: str,
                bill_type_enum: UtilityType,
                page_split: Tuple[int, int]
            ) -> Tuple[UUID, UUID, ParsedBillData]:
            """
            Function that sends the parsing requests and updates relevant job and parsed bill status 
            """
            async with get_db_session() as session:
                try:
                    bill_schema, bill_template = determine_bill_schema(bill_type_enum)
                    # to add when we have as-we-go updates
                    # await update_bill(session, bill_id, BillStatusEnum.PARSING)
                    res = await self.parse_bill(text, bill_schema, bill_template)
                    await update_bill(
                        db_session=session,
                        bill_id=bill_id,
                        status=BillStatusEnum.AWAITING_CONFIRMATION,
                        parsed_bill=res
                    )

                    return (image_id, bill_id, ParsedBillData(
                        error=False,
                        retryable=False,
                        bill_type=bill_type_enum,
                        page_splits=page_split,
                        parsed_bill=res
                    ))
                except Exception as e:
                    await update_bill(
                        session, 
                        bill_id, 
                        status=BillStatusEnum.FAILED, 
                        parsed_bill=None
                    )

                    return (image_id, bill_id, ParsedBillData(
                        error=True,
                        error_message=str(e),
                        retryable=True,
                        page_splits=page_split,
                        bill_type=bill_type_enum
                    ))

        tasks = []
        for image_id, bill_data in pdf_text.items():
            for bill_id, metadata in bill_data.items():
                pages_text, bill_type_enum, page_split = metadata
                tasks.append(send_parse_request(image_id=image_id, bill_id=bill_id, text=pages_text, bill_type_enum=bill_type_enum, page_split=page_split))
        result = await asyncio.gather(*tasks)

        resp: Dict[UUID, ParsePdfResult] = {}
        for res in result:
            image_id, bill_id, bill_data = res
            if image_id not in resp:
                resp[image_id] = ParsePdfResult()
            resp[image_id].bills[bill_id] = bill_data

        # TODO: do we want to fail on partial successes? (we currently dont)
        all_failed = all(bill_data.error
                        for pdf_data in resp.values()
                        for bill_data in pdf_data.bills.values()
                    )
        await update_job(self.db_session, job_id, status=JobStatusEnum.PARSED if not all_failed else JobStatusEnum.FAILED)
        return ParseBillsResponse(data=resp)

    async def parse_bill(self, text: str, bill_schema: Type[BaseModel], template: str) -> Dict:
        """
        Sends request to OpenAI to parse bill depending on Bill type.

        Args:
            text: extracted text from bill
            bill_schema: BaseModel schema for bill type
            template: prompt template for bill type

        Returns:
            parsed bill data as per schema
        """ 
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

        return json.loads(output.data.json())  # type: ignore

def process_pdf_pages(pdf_metadata: Dict[UUID, Tuple[bytes, List[Bills]]]) -> Dict[UUID, Dict[UUID, Tuple]]:
        """
        Processes PDFs based on their splits (runs in a child process)

        Args:
            pdf_metadata (Dict[str, Tuple[bytes, List[Bills]]]): A dictionary mapping PDF names to their byte content and parsed bill entries.
            NOTE: entries are sorted by their splits.

        Returns:
            Dict[UUID, Dict[UUID, str]]: A dictionary mapping image IDs to their bill IDs and extracted text.
        """
        res: Dict[UUID, Dict[UUID, Tuple]] = defaultdict(dict)
        for image_id, (pdf_bytes, entries) in pdf_metadata.items():
            for entry in entries:
                # fetch text for this entry's page splits
                pages_text = process_pdf(pdf_bytes, pages=(entry.page_start, entry.page_end))
                assert isinstance(pages_text, str), f"Expected string for pages_text, got {type(pages_text)}"

                res[image_id][entry.id] = (pages_text, entry.bill_type_enum, (entry.page_start, entry.page_end))

        return res
