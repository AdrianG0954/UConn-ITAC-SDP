from uuid import uuid4, UUID
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.db_models.jobs import Jobs, JobStatusEnum
from backend.db_models.users import Users

class JobRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def createJob(
            self, 
            user_id: UUID, 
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
            created_by=user_id,
            year=year,
            company_code=company_code,
            status=status
        )
        self.db_session.add(new_job) 
        return job_id
    
    async def getJobs(self, user_id: UUID, filters: dict | None = None, sort: dict | None = None):
        # Validate user exists first
        existing_user = await self.db_session.get(Users, user_id)
        if not existing_user:
            raise ValueError(f"User {user_id} not found")
        
        query = select(Jobs).where(Jobs.created_by == user_id)
        result = await self.db_session.execute(query) 
        job_objects = result.scalars().all()
        return job_objects

    async def updateJob(self, job_id: UUID, updates: Jobs) -> None:
        """
        Update job fields. Only non-None fields in 'updates' will be applied.
        
        Args:
            job_id: The job to update
            updates: Jobs object with fields to update (None fields are ignored)
        
        Raises:
            ValueError: If job not found
        """
        existing_job = await self.db_session.get(Jobs, job_id)
        if not existing_job:
            raise ValueError(f"Job {job_id} not found")
        
        if updates.year is not None:
            existing_job.year = updates.year
        if updates.company_code is not None:
            existing_job.company_code = updates.company_code
        if updates.status is not None:
            existing_job.status = updates.status
        
    async def deleteJob(self, job_id: UUID) -> None:
        """
        Delete a job from the database.
        """
        job = await self.db_session.get(Jobs, job_id)
        if job:
            await self.db_session.delete(job)