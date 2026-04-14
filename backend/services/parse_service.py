import json
import asyncio
from uuid import UUID
from io import BytesIO
from typing import Dict, List, Tuple, Type, Optional, Any

from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from backend.config import _process_pool_executor, get_bucket_name, get_sync_s3_client, get_ocr_enabled_for_job
from backend.repository.bills_repository import BillsRepository
from backend.endpoints.schemas import ParseBillsRequest, ParseBillsResponse, ParsedBillData, ParsePdfResult
from backend.models.helpers import determine_bill_schema
from backend.core.bill_parser import process_pdf
from backend.core.parsed_bill_order import normalize_parsed_bill_key_order
from backend.config import MODEL, get_openai_client
from backend.repository.config import get_db_session
from backend.db_models.bills import Bills, BillStatusEnum
from backend.db_models.jobs import JobStatusEnum
from backend.db_models.users import Users
from backend.models.bill_keywords import UtilityType
from backend.services.helpers import update_bill, update_job, get_image_object
from backend.models.schemas import make_result_schema
from backend.models.prompts import ADDITIONAL_CONTEXT_HEADER


def _parse_response_has_failures(data: Dict[UUID, ParsePdfResult]) -> bool:
    """Checks for image and bill level errors"""
    for pdf in data.values():
        if pdf.error:
            return True
        if any(b.error for b in pdf.bills.values()):
            return True
    return False


class ParseService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
        self.bill_repo = BillsRepository(db_session)

    async def parse(self, user: Users, job_id: UUID, parse_requests: List[ParseBillsRequest]) -> ParseBillsResponse:
        """
        Service to prepare and process bill parsing requests
        """
        data: Dict[UUID, ParsePdfResult] = {}
        pdf_metadata: Dict[UUID, Tuple[str, List[Bills], Optional[str]]] = {}

        for parse_request in parse_requests:
            image_id = parse_request.image_id
            try:
                image_object = await get_image_object(self.db_session, user_id=user.id, image_id=image_id)
                if not image_object:
                    raise ValueError(f"No image object found for image_id {image_id}")

                entries = await self.bill_repo.get_bills(user_id=user.id, job_id=job_id, bill_ids=parse_request.bill_ids)
                if not entries:
                    raise ValueError(f"No parsed bill entries found for image {image_object.pdf_name} with job_id {job_id}")

                pdf_metadata[parse_request.image_id] = (image_object.object_key, list(entries), parse_request.additional_context)
            except Exception as e:
                # TODO: logging
                err = f"Error fetching PDF data for {image_id}: {str(e)}"
                print(err)
                data[parse_request.image_id] = ParsePdfResult(
                    error=True,
                    error_message=err,
                ) 

        if not pdf_metadata:
            if data and _parse_response_has_failures(data):
                await update_job(self.db_session, user_id=user.id, job_id=job_id, status=JobStatusEnum.FAILED)
            return ParseBillsResponse(job_id=job_id, data=data)

        ocr_flag = get_ocr_enabled_for_job()
        # Grab text from PDFs
        event_loop = asyncio.get_event_loop()
        pages_text = await event_loop.run_in_executor(
            _process_pool_executor,
            process_pdf_pages,
            pdf_metadata,
            ocr_flag,
        )

        parsed = await self.parse_pdfs(user_id=user.id, job_id=job_id, pages_text=pages_text)
        
        # data contains potential pdf fetching errors while parsed.data contains parsing results
        merged_data = {**data, **parsed.data}
        await update_job(
            self.db_session,
            user_id=user.id,
            job_id=job_id,
            status=JobStatusEnum.PARSED if not _parse_response_has_failures(merged_data) else JobStatusEnum.FAILED,
        )
        return ParseBillsResponse(job_id=job_id, data=merged_data)
    

    async def parse_pdfs(self, user_id: UUID, job_id: UUID, pages_text: Dict[UUID, Any]) -> ParseBillsResponse:
        """
        Sends PDF parsing requests for the specified jobs. (to OpenAI API)
        """
        # to add when we have as-we-go updates
        # create a short-lived session to update job status
        # await update_job(self.db_session, job_id, Jobs(status=JobStatusEnum.PARSING))

        async def send_parse_request(
                image_id: UUID,
                bill_id: UUID,
                text: str,
                additional_context: Optional[str],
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
                    res = await self.parse_bill(text, additional_context, bill_schema, bill_template)
                    res = normalize_parsed_bill_key_order(res) or {}
                    await update_bill(
                        db_session=session,
                        user_id=user_id,
                        job_id=job_id,
                        bill_id=bill_id,
                        status=BillStatusEnum.AWAITING_CONFIRMATION,
                        error_message="",
                        parsed_bill=res
                    )

                    return (image_id, bill_id, ParsedBillData(
                        error=False,
                        bill_type=bill_type_enum,
                        page_splits=page_split,
                        parsed_bill=res
                    ))
                except Exception as e:
                    try:
                        await update_bill(
                            db_session=session,
                            user_id=user_id,
                            job_id=job_id,
                            bill_id=bill_id,
                            status=BillStatusEnum.FAILED,
                            error_message=str(e),
                        )
                    except Exception as db_err:
                        print(f"Failed to mark bill {bill_id} FAILED after parse error: {db_err}")

                    return (image_id, bill_id, ParsedBillData(
                        error=True,
                        error_message=str(e),
                        page_splits=page_split,
                        bill_type=bill_type_enum
                    ))

        tasks = []
        for image_id, payload in pages_text.items():
            additional_context = payload["additional_context"]
            for bill_id, (text, bill_type_enum, page_split) in payload["bills"].items():
                tasks.append(
                    send_parse_request(
                        image_id=image_id,
                        bill_id=bill_id,
                        text=text,
                        additional_context=additional_context,
                        bill_type_enum=bill_type_enum,
                        page_split=page_split,
                    )
                )
        result = await asyncio.gather(*tasks)

        resp: Dict[UUID, ParsePdfResult] = {}
        for res in result:
            image_id, bill_id, bill_data = res
            if image_id not in resp:
                resp[image_id] = ParsePdfResult()
            resp[image_id].bills[bill_id] = bill_data

        return ParseBillsResponse(data=resp)

    async def parse_bill(
            self,
            text: str,
            additional_context: Optional[str],
            bill_schema: Type[BaseModel],
            template: str
    ) -> Dict:
        """
        Sends request to OpenAI to parse bill depending on Bill type.
        """ 
        if additional_context:
            template = template + "\n\n" + ADDITIONAL_CONTEXT_HEADER + additional_context.strip()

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

def process_pdf_pages(
    pdf_metadata: Dict[UUID, Tuple[str, List[Bills], Optional[str]]],
    ocr_enabled: bool = True,
) -> Dict[UUID, Any]:
        """
        Child-process worker: S3 download + OCR here; parent passes object_key and bill rows only.
        NOTE: entries are sorted by their splits.
        """
        s3_client = get_sync_s3_client()
        res: Dict[UUID, Any] = {}
        try:
            for image_id, (object_key, entries, additional_context) in pdf_metadata.items():
                bills: Dict[UUID, Tuple[str, Optional[UtilityType], Tuple[int, int]]] = {}
                for entry in entries:
                    # fetch PDF bytes from S3
                    with BytesIO() as buffer:
                        s3_client.download_fileobj(
                            Bucket=get_bucket_name(),
                            Key=object_key,
                            Fileobj=buffer,
                        )
                        buffer.seek(0)
                        # fetch text for this entries pages
                        entry_text = process_pdf(
                            buffer.getvalue(),
                            pages=(entry.page_start, entry.page_end),
                            ocr_enabled=ocr_enabled,
                        )
                        assert isinstance(entry_text, str), f"Expected string for entry_text, got {type(entry_text)}"

                    bills[entry.id] = (entry_text, entry.bill_type_enum, (entry.page_start, entry.page_end))
                res[image_id] = {
                    "additional_context": additional_context,
                    "bills": bills,
                }
        except Exception as e:
            print(f"Error processing PDF pages: {str(e)}")
            raise
        finally:
            s3_client.close()
        return res
