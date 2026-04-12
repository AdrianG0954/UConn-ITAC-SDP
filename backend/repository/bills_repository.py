from typing import Dict, List, Optional, Any
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update, select, delete

from backend.core.parsed_bill_order import normalize_parsed_bill_key_order
from backend.db_models.bills import Bills, BillStatusEnum
from backend.db_models.jobs import Jobs
from backend.db_models.images import ImageObjects
from backend.models.bill_keywords import UtilityType

class BillsRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create_bill(
            self,
            user_id: UUID,
            job_id: UUID,
            image_id: UUID,
            status: BillStatusEnum,
            bill_type_enum: Optional[UtilityType] = None,
            bill_type_confidence: Optional[float] = None,
            page_start: Optional[int] = None,
            page_end: Optional[int] = None,
            error_message: Optional[str] = None,
            parsed_bill: Optional[dict] = None,
    ) -> UUID:
        # Ensure the user owns the job and the image belongs to the same job.
        job_stmt = select(Jobs.id).where(Jobs.id == job_id, Jobs.created_by == user_id)
        job_res = await self.db_session.execute(job_stmt)
        if job_res.scalar_one_or_none() is None:
            raise ValueError("Job not found")

        image_stmt = select(ImageObjects).where(
            ImageObjects.id == image_id,
            ImageObjects.uploaded_by == user_id,
            ImageObjects.job_id == job_id,
        )
        image_res = await self.db_session.execute(image_stmt)
        if image_res.scalar_one_or_none() is None:
            raise ValueError("Image not found")

        if parsed_bill is not None:
            parsed_bill = normalize_parsed_bill_key_order(parsed_bill)

        bill_id = uuid4()
        to_add = Bills(
            id=bill_id,
            job_id=job_id,
            image_id=image_id,
            bill_type_enum=bill_type_enum,
            bill_type_confidence=bill_type_confidence,
            page_start=page_start,
            page_end=page_end,
            status=status,
            error_message=error_message,
            parsed_bill=parsed_bill,
        )
        self.db_session.add(to_add)
        return bill_id

    async def get_bills(self, user_id: UUID, job_id: UUID, bill_ids: List[UUID]):
        """Get bills by job ID and bill IDs, scoped to user ownership."""
        stmt = select(Bills)\
        .join(Jobs, Jobs.id == Bills.job_id)\
        .where(
            Bills.job_id == job_id,
            Bills.id.in_(bill_ids),
            Jobs.created_by == user_id,
        )\
        .order_by(Bills.page_start, Bills.page_end)
        
        res = await self.db_session.execute(stmt)
        rows = res.scalars().all()

        if len(rows) != len(bill_ids):
            raise ValueError("One or more parsed bills not found.")
        return rows

    async def update_bill(
            self, 
            user_id: UUID,
            job_id: UUID,
            bill_id: UUID,
            update_data: Dict[str, Any],
        ) -> Optional[UUID]:
        stmt = (
            update(Bills)
            .where(
                Bills.id == bill_id,
                Bills.job_id == job_id,
                Bills.job_id.in_(select(Jobs.id).where(Jobs.id == job_id, Jobs.created_by == user_id)),
            )
            .values(**update_data)
            .returning(Bills.id)
        )
        res = await self.db_session.execute(stmt)
        return res.scalar_one_or_none()

    async def get_all_bills(self, user_id: UUID, job_id: UUID) -> list[Bills]:
        """
        Get all bills related to job_id
        """
        # Retrieve Bills related to job_id
        query = (
            select(Bills)
            .join(Jobs, Jobs.id == Bills.job_id)
            .where(Bills.job_id == job_id, Jobs.created_by == user_id)
        )

        result = await self.db_session.execute(query) 
        return list(result.scalars().all())

    async def get_bill(self, user_id: UUID, bill_id: UUID) -> Optional[Bills]:
        """
        Fetch a bill only if it belongs to a job owned by user_id.
        """
        stmt = (
            select(Bills)
            .join(Jobs, Jobs.id == Bills.job_id)
            .where(Bills.id == bill_id, Jobs.created_by == user_id)
        )
        res = await self.db_session.execute(stmt)
        return res.scalar_one_or_none()

    async def delete_bill(self, user_id: UUID, bill_id: UUID) -> bool:
        """
        Delete a bill only if it belongs to a job owned by user_id.

        Returns:
            bool: True if deleted, False if bill not found/unauthorized.
        """
        bill = await self.get_bill(user_id=user_id, bill_id=bill_id)
        if bill is None:
            return False
        stmt = delete(Bills).where(Bills.id == bill_id)
        await self.db_session.execute(stmt)
        return True
