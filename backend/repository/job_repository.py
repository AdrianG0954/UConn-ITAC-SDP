from uuid import uuid4, UUID
from typing import Optional, Dict, Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update, delete

from backend.db_models.jobs import Jobs, JobStatusEnum

class JobRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create_job(
            self, 
            created_by: UUID, 
            year: int, 
            company_code: str, 
            status: JobStatusEnum = JobStatusEnum.CLASSIFYING
        ) -> UUID:
        """
        Create a new job in the database.

        Returns: The ID of the newly created job (for downstream processing)
        """
        job_id = uuid4()
        new_job = Jobs(
            id=job_id,
            created_by=created_by,
            year=year,
            company_code=company_code,
            status=status
        )
        self.db_session.add(new_job)

        return job_id

    async def get_job(self, job_id: UUID) -> Optional[Jobs]:
        return await self.db_session.get(Jobs, job_id)

    async def update_job(
            self, 
            job_id: UUID,
            status: Optional[JobStatusEnum], 
            year: Optional[int], 
            company_code: Optional[str]
        ) -> Optional[UUID]:
        """
        Update job. Only non-None fields in 'updates' will be applied.
        """
        updates: Dict[str, Any] = {}
        if status is not None:
            updates["status"] = status
        if year is not None:
            updates["year"] = year
        if company_code is not None:
            updates["company_code"] = company_code

        stmt = update(Jobs).where(Jobs.id == job_id).values(**updates).returning(Jobs.id)
        res = await self.db_session.execute(stmt)
        return res.scalar_one_or_none()


    async def delete_job(self, job_id: UUID) -> None:
        """
        Delete a job from the database.
        """
        stmt = delete(Jobs).where(Jobs.id == job_id)
        await self.db_session.execute(stmt)
