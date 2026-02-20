from uuid import UUID, uuid4
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select 

from backend.db_models.parsed_bills import ParsedBills, BillStatusEnum
from backend.db_models.jobs import Jobs
from backend.models.bill_keywords import UtilityType

class ParsedBillsRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create_parsed_bill(
            self,
            job_id: UUID,
            image_id: UUID,
            bill_type_enum: UtilityType,
            page_start: int,
            page_end: int,
    ) -> None:
        parsed_bill_id = uuid4()
        new_bill = ParsedBills(
            id=parsed_bill_id,
            job_id=job_id,
            image_id=image_id,
            bill_type_enum=bill_type_enum,
            page_start=page_start,
            page_end=page_end
        )

        self.db_session.add(new_bill)

    async def update_parsed_bill(self, parsed_bill_id: UUID, updates: ParsedBills) -> None:
        existing_bill = await self.db_session.get(ParsedBills, parsed_bill_id)
        if not existing_bill:
            raise ValueError(f"Parsed bill with ID {parsed_bill_id} not found")

        if updates.bill_type_enum:
            existing_bill.bill_type_enum = updates.bill_type_enum
        if updates.page_start:
            existing_bill.page_start = updates.page_start
        if updates.page_end:
            existing_bill.page_end = updates.page_end
        if updates.status:
            existing_bill.status = updates.status
        if updates.error_message:
            existing_bill.error_message = updates.error_message
        if updates.parsed_bill:
            existing_bill.parsed_bill = updates.parsed_bill
        if updates.model:
            existing_bill.model = updates.model

        self.db_session.add(existing_bill)

    async def get_parsed_bill_statuses(self, job_id: UUID) -> list[tuple[UUID,BillStatusEnum]]:
        """
        Get all bill id's and their statuses from Job, job_id
        
        Args:
            job_id: The job's id

        Raises:
            ValueError: If job is not found
        """
        # Validate job exists first
        existing_job = await self.db_session.get(Jobs, job_id)
        if not existing_job:
            raise ValueError(f"Job {job_id} not found")

        # Retrieve all parsed bills id and status related to the Job
        query = select(ParsedBills.id, ParsedBills.status).where(ParsedBills.job_id==job_id)

        result = await self.db_session.execute(query) 
        join_object = result.all()
        return join_object
