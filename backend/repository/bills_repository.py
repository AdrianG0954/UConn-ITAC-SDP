from typing import Dict, List, Optional, Any
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update, select, delete

from backend.db_models.bills import Bills, BillStatusEnum
from backend.db_models.jobs import Jobs
from backend.models.bill_keywords import UtilityType

class BillsRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create_bill(
            self,
            job_id: UUID,
            image_id: UUID,
            status: BillStatusEnum,
            bill_type_enum: Optional[UtilityType] = None,
            page_start: Optional[int] = None,
            page_end: Optional[int] = None,
            error_message: Optional[str] = None,
            parsed_bill: Optional[dict] = None,
    ) -> UUID:
        bill_id = uuid4()
        to_add = Bills(
            id=bill_id,
            job_id=job_id,
            image_id=image_id,
            bill_type_enum=bill_type_enum,
            page_start=page_start,
            page_end=page_end,
            status=status,
            error_message=error_message,
            parsed_bill=parsed_bill,
        )
        self.db_session.add(to_add)
        return bill_id

    async def get_bills(self, job_id: UUID, bill_ids: List[UUID]):
        """Get bills by job ID and bill IDs."""
        stmt = select(Bills)\
        .where(
            Bills.job_id == job_id,
            Bills.id.in_(bill_ids)
        )\
        .order_by(Bills.page_start, Bills.page_end)
        
        res = await self.db_session.execute(stmt)
        rows = res.scalars().all()

        if len(rows) != len(bill_ids):
            raise ValueError("One or more parsed bills not found.")
        return rows

    async def update_bill(
            self, 
            bill_id: UUID, 
            status: BillStatusEnum,
            job_id: Optional[UUID] = None,
            bill_type_enum: Optional[UtilityType] = None,
            page_start: Optional[int] = None,
            page_end: Optional[int] = None,
            error_message: Optional[str] = None,
            parsed_bill: Optional[dict] = None,
        ) -> Optional[UUID]:
        updates: Dict[str, Any] = {
            "status": status
        }
        if job_id is not None:
            updates["job_id"] = job_id
        if bill_type_enum is not None:
            updates["bill_type_enum"] = bill_type_enum
        if page_start is not None:
            updates["page_start"] = page_start
        if page_end is not None:
            updates["page_end"] = page_end
        if error_message is not None:
            updates["error_message"] = error_message
        if parsed_bill is not None:
            updates["parsed_bill"] = parsed_bill

        stmt = (
            update(Bills)
            .where(Bills.id == bill_id)
            .values(**updates)
            .returning(Bills.id)
        )
        res = await self.db_session.execute(stmt)
        return res.scalar_one_or_none()

    async def confirm_bills(self, job_id: UUID, confirmations: List[Dict]) -> None:
        """
        Updates bills with confirmed data (classification or parse data).
        Reusable for both classification and parse confirmations.

        Args:
            job_id (UUID): The job ID to confirm bills for
            confirmations (List[Dict]): List of dicts with bill_id and fields to update
                Can include: 'status', 'bill_type_enum', 'page_start', 'page_end', 'parsed_bill'
        """
        for confirmation in confirmations:
            bill_id = confirmation.get("bill_id")
            if not bill_id:
                continue
            
            # Build update dict with only fields present in confirmation
            update_dict = {}
            if "status" in confirmation:
                update_dict["status"] = confirmation["status"]
            if "bill_type_enum" in confirmation:
                update_dict["bill_type_enum"] = confirmation["bill_type_enum"]
            if "page_start" in confirmation:
                update_dict["page_start"] = confirmation["page_start"]
            if "page_end" in confirmation:
                update_dict["page_end"] = confirmation["page_end"]
            if "parsed_bill" in confirmation:
                update_dict["parsed_bill"] = confirmation["parsed_bill"]
            
            if update_dict:
                stmt = (
                    update(Bills)
                    .where(Bills.id == bill_id, Bills.job_id == job_id)
                    .values(**update_dict)
                )
                await self.db_session.execute(stmt)

    async def get_all_bills(self, job_id: UUID) -> list[Bills]:
        """
        Get all bills related to job_id
        
        Args:
            job_id: The job's id

        Returns:
            list[Bills]: List of Bill objects belonging to job_id
        """
        # Retrieve Bills related to job_id
        query = select(Bills).where(Bills.job_id==job_id)

        result = await self.db_session.execute(query) 
        return list(result.scalars().all())

    async def get_bill(self, bill_id: UUID) -> Optional[Bills]:
        """
        Get bill from bills table
        
        Args:
            bill_id: The bill's id

        Returns:
            Bills: Bills object belonging to bill_id
        """
        return await self.db_session.get(Bills, bill_id)

    async def delete_bill(self, bill_id: UUID) -> None:
        """
        Removes a bill with bill_id from bills table

        Args:
        - bill_id (UUID): The specific bill's id
        """
        stmt = delete(Bills).where(Bills.id == bill_id)
        await self.db_session.execute(stmt)
