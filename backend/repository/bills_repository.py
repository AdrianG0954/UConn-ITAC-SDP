from typing import Dict, List
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update, bindparam, select, func

from backend.db_models.bills import Bills, BillStatusEnum
from backend.db_models.jobs import Jobs

class BillsRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create_bill(
            self,
            to_add: Bills
    ) -> None:
        self.db_session.add(to_add)

    async def fetch_bills(self, job_id: UUID, bill_ids: List[UUID]):
        stmt = select(Bills)\
        .where(
            Bills.job_id == job_id,
            Bills.id.in_(bill_ids),
            Bills.status == BillStatusEnum.CONFIRMED
        )\
        .order_by(Bills.page_start, Bills.page_end)
        
        res = await self.db_session.execute(stmt)
        rows = res.scalars().all()

        if len(rows) != len(bill_ids):
            raise ValueError("One or more parsed bills not found or not confirmed.")
        return rows

    async def update_bill(self, bill_id: UUID, updates: Bills) -> None:
        existing_bill = await self.db_session.get(Bills, bill_id)
        if not existing_bill:
            raise ValueError(f"Parsed bill with ID {bill_id} not found")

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

    async def confirm_bills(self, updates: List[Dict]) -> None:
        """
        Batch updates parsed bills with the confirmed bill type and splits.

        Args:
            updates (List[Dict]): A list of dictionaries containing the updates to be made to the parsed bills.
            NOTE: Must include 'bill_id', 'bill_type_enum', 'page_start', and 'page_end' keys.
        """
        # verify all IDs exist and are not confirmed
        stmt = select(func.count()).select_from(Bills).where(
            Bills.id.in_([bill_data["bill_id"] for bill_data in updates])
        )
        res = await self.db_session.execute(stmt)
        count = res.scalar() or 0
        if count != len(updates):
            raise ValueError("One or more parsed bills not found.")

        stmt = (
            update(Bills.__table__)
            .where(Bills.id == bindparam("bill_id"))
            .values(
                bill_type_enum=bindparam("bill_type_enum"),
                page_start=bindparam("page_start"),
                page_end=bindparam("page_end"),
                status=bindparam("status", value=BillStatusEnum.CONFIRMED)
            )
            .execution_options(synchronize_session=False)
        )

        await self.db_session.execute(stmt, [
            {
                "bill_id": bill_data["bill_id"],
                "bill_type_enum": bill_data["bill_type_enum"],
                "page_start": bill_data["page_start"],
                "page_end": bill_data["page_end"]
            } for bill_data in updates
        ])

    async def get_bills(self, job_id: UUID) -> list[Bills]:
        """
        Get all bills related to job_id
        
        Args:
            job_id: The job's id

        Returns:
            list[Bills]: List of Bill objects belonging to job_id

        Raises:
            ValueError: If job is not found
        """
        # Validate job exists first
        existing_job = await self.db_session.get(Jobs, job_id)
        if not existing_job:
            raise ValueError(f"Job {job_id} not found")

        # Retrieve Bills related to job_id
        query = select(Bills).where(Bills.job_id==job_id)

        result = await self.db_session.execute(query) 
        return result.scalars().all()

    async def get_bill(self, bill_id: UUID) -> Bills:
        """
        Get bill from bills table
        
        Args:
            bill_id: The bill's id

        Returns:
            Bills: Bills object belonging to bill_id

        Raises:
            ValueError: If job is not found
        """
        # Validate bill exists first
        existing_job = await self.db_session.get(Bills, bill_id)
        if not existing_job:
            raise ValueError(f"Bill {bill_id} not found")

        return existing_job

    async def delete_bill(self, bill_id: UUID) -> None:
        """
        Removes a bill with bill_id from bills table

        Args:
        - bill_id (UUID): The specific bill's id

        Raises:
            ValueError: If job is not found
        """
         # Validate bill exists first
        existing_job = await self.db_session.get(Bills, bill_id)
        if not existing_job:
            raise ValueError(f"Bill {bill_id} not found")
        
        await self.db_session.delete(existing_job)
