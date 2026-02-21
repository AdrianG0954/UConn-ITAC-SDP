from uuid import UUID
from typing import List, Dict

from backend.endpoints.schemas import ConfirmedBillInfo
from backend.db_models.parsed_bills import ParsedBills
from backend.models.bill_keywords import UtilityType
from backend.repository.config import get_db_session
from backend.repository.parsed_bills_repository import ParsedBillsRepository

async def confirm_parsed_bills_service(req: List[ConfirmedBillInfo]):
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
            "bill_id": bill_data.id,
            "page_start": bill_data.split[0],
            "page_end": bill_data.split[1],
            "bill_type_enum": UtilityType(bill_data.bill_type.lower())
        })

    await confirm_parsed_bills(to_update)

async def confirm_parsed_bills(updates: List[Dict]) -> None:
    try:
        async with get_db_session() as session:
            repo = ParsedBillsRepository(session)
            await repo.confirm_parsed_bills(updates=updates)
    except Exception as e:
        # TODO: Logging
        print(f"Failed to confirm parsed bills: {str(e)}")
        raise e

async def update_parsed_bill(parsed_bill_id: UUID, updates: ParsedBills) -> None:
    try:
        async with get_db_session() as db_session:
            await ParsedBillsRepository(db_session).update_parsed_bill(parsed_bill_id, updates)
    except Exception as e:
        # TODO: Logging
        print(f"Failed to update parsed bill {parsed_bill_id}: {str(e)}")
        raise e