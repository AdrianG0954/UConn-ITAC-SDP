from typing import List, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from backend.endpoints.schemas import ConfirmedBillInfo
from backend.models.bill_keywords import UtilityType
from backend.repository.bills_repository import BillsRepository

class BillService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def confirm_bills_service(self, req: List[ConfirmedBillInfo]):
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
                "page_start": bill_data.pages[0],
                "page_end": bill_data.pages[1],
                "bill_type_enum": UtilityType(bill_data.bill_type.lower())
            })

        await self.confirm_bills(to_update)

    async def confirm_bills(self, updates: List[Dict]) -> None:
        try:
            repo = BillsRepository(self.db_session)
            await repo.confirm_bills(updates=updates)
        except Exception as e:
            # TODO: Logging
            print(f"Failed to confirm parsed bills: {str(e)}")
            raise e
    