from uuid import UUID
from typing import List, Dict

from backend.endpoints.schemas import ConfirmedBillInfo, GetBillsResponse, GetBillResponse
from backend.models.bill_keywords import UtilityType
from backend.repository.config import get_db_session
from backend.repository.bills_repository import BillsRepository

async def confirm_bills_service(req: List[ConfirmedBillInfo]):
    """
    Update parsed bills with confirmed bill type and splits.

    Args:
        req (ConfirmParsedBillsRequest): contains a mapping of bill IDs to their confirmed bill type and splits.
    
    Response:
        ConfirmParsedBillsResponse: states whether an error occurred during the update process.
    """
    to_update: List[Dict] = []
    for bill_data in req:

        to_update.append({
            "bill_id": bill_data.bill_id,
            "page_start": bill_data.split[0],
            "page_end": bill_data.split[1],
            "bill_type_enum": UtilityType(bill_data.bill_type.lower())
        })

    await confirm_bills(to_update)

async def confirm_bills(updates: List[Dict]) -> None:
    try:
        async with get_db_session() as session:
            repo = BillsRepository(session)
            await repo.confirm_bills(updates=updates)
    except Exception as e:
        # TODO: Logging
        print(f"Failed to confirm parsed bills: {str(e)}")
        raise e
    
async def retrieve_bills(job_id: UUID)-> GetBillsResponse:
    """
    Gets all parsed_bill's id's and status's pertaining to a specific Job using ParsedBillsRepository

    Args:
        - job_id: UUID of job

    Returns:
        - GetBillsResponse: A list of all parsed_bill ids grouped by image_id
    """
    async with get_db_session() as db_session:
        parsed_bills_repo = BillsRepository(db_session)
        parsed_bills = await parsed_bills_repo.get_bills(job_id)
        grouped = {}

        for bill in parsed_bills:
            image_id = bill.image_id
            bill_id = bill.id
            if image_id not in grouped:
                grouped[image_id] = []

            grouped[image_id].append({
                "bill_id": bill_id
            })
        return GetBillsResponse(bills=grouped)
    
async def retrieve_bill(bill_id: UUID) -> GetBillResponse:
    """
    Args:
    - bill_id (UUID): Specific Job UUID 

    Returns:
    - GetBillResponse: Grabs page_start, page_end, error_message, and parsed_bill column values for the specific bill
    """
    async with get_db_session() as db_session:
        bill_repo = BillsRepository(db_session)
        bill_info = await bill_repo.get_bill(bill_id)
        if not bill_info.error_message:
            bill_error_message = "" 
        if not bill_info.parsed_bill:
            bill_error_parsed_bill = {}
        
        return GetBillResponse(page_start=bill_info.page_start, page_end=bill_info.page_end, 
                               error_message=bill_error_message, parsed_bill=bill_error_parsed_bill) 
