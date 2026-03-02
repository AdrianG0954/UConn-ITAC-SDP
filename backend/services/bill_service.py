from uuid import UUID
from typing import List, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from backend.endpoints.schemas import ConfirmedBillInfo
from backend.models.bill_keywords import UtilityType
from backend.repository.bills_repository import BillsRepository, BillStatusEnum

class BillService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def confirm_bills_service(self, job_id: UUID, req: List[ConfirmedBillInfo]):
        """
        Update parsed bills with confirmed bill type and splits.

        Args:
            req (ConfirmParsedBillsRequest): contains a mapping of bill IDs to their confirmed bill type and splits.
        
        Response:
            ConfirmParsedBillsResponse: states whether an error occurred during the update process.
        """
        to_confirm: List[Dict] = []
        for bill_data in req:

            to_confirm.append({
                "bill_id": bill_data.bill_id,
                "page_start": bill_data.pages[0],
                "page_end": bill_data.pages[1],
                "bill_type_enum": UtilityType(bill_data.bill_type.lower()),
                "status": BillStatusEnum.CONFIRMED
            })

        await self.confirm_bills(job_id=job_id, confirmations=to_confirm)

    async def confirm_bills(self, job_id: UUID, confirmations: List[Dict]) -> None:
        try:
            repo = BillsRepository(self.db_session)

            bills = await repo.get_bills(job_id=job_id, bill_ids=[bill_data["bill_id"] for bill_data in confirmations])
            if len(bills) != len(confirmations):
                raise ValueError("One or more parsed bills not found.")
            
            await repo.confirm_bills(job_id=job_id, confirmations=confirmations)
            await self.db_session.flush() # flush to raise any potential errors
        except Exception as e:
            # TODO: Logging
            print(f"Failed to confirm parsed bills: {str(e)}")
            raise e
    