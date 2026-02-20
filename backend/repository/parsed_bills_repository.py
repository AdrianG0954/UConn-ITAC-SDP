from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_models.parsed_bills import ParsedBills

class ParsedBillsRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create_parsed_bill(
            self,
            to_add: ParsedBills
    ) -> None:
        self.db_session.add(to_add)

    async def update_parsed_bill(self, parsed_bill_id: UUID, updates: ParsedBills) -> None:
        existing_bill = await self.db_session.get(ParsedBills, parsed_bill_id)
        if not existing_bill:
            raise ValueError(f"Parsed bill with ID {parsed_bill_id} not found")

        if updates.bill_type_enum is not None:
            existing_bill.bill_type_enum = updates.bill_type_enum
        if updates.page_start is not None:
            existing_bill.page_start = updates.page_start
        if updates.page_end is not None:
            existing_bill.page_end = updates.page_end
        if updates.status is not None:
            existing_bill.status = updates.status
        if updates.error_message is not None:
            existing_bill.error_message = updates.error_message
        if updates.parsed_bill is not None:
            existing_bill.parsed_bill = updates.parsed_bill
        if updates.model is not None:
            existing_bill.model = updates.model

        self.db_session.add(existing_bill)
