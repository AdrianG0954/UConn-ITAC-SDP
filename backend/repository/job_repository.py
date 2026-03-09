from uuid import uuid4, UUID
from typing import Optional, Dict, Any, List

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete

from backend.db_models.jobs import Jobs, JobStatusEnum
from backend.endpoints.schemas import GetJobsQueryParams, SortDirection

class JobRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create_job(
            self, 
            name: str,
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
            name=name,
            created_by=created_by,
            year=year,
            company_code=company_code,
            status=status
        )
        self.db_session.add(new_job)

        return job_id
    
    async def get_jobs(self, user_id: UUID, query_params: GetJobsQueryParams) -> List[Jobs]:
        """
        Get all Job entries for a user_id and potentially filter them
        
        Args:
            user_id: The user's id
            query_params: Contains all query params for filtering and sorting Jobs table

        Returns: 
            list[Jobs]: List of Jobs objects belonging to user_id
        """
        # Retrieve Jobs for user_id
        stmt = select(Jobs).where(Jobs.created_by == user_id)

        # Filter by status if it is in query param
        if query_params.filter_status:
            stmt = stmt.where(Jobs.status == query_params.filter_status.value)

        # Sort by sort_by value and sort_direction if it is in query param
        if query_params.sort_by and query_params.sort_direction:
            job_column = getattr(Jobs, query_params.sort_by.value)
            if query_params.sort_direction == SortDirection.ASC:
                stmt = stmt.order_by(job_column.asc())
            else:
                stmt = stmt.order_by(job_column.desc())

        result = await self.db_session.execute(stmt)
        job_objects = list(result.scalars().all())
        return job_objects

    async def get_job(self, job_id: UUID) -> Optional[Jobs]:
        return await self.db_session.get(Jobs, job_id)

    async def update_job(
            self, 
            job_id: UUID,
            name: Optional[str] = None,
            status: Optional[JobStatusEnum] = None,
            year: Optional[int] = None,
            company_code: Optional[str] = None
        ) -> Optional[UUID]:
        """
        Update job. Only non-None fields in 'updates' will be applied.
        """
        updates: Dict[str, Any] = {}
        if name is not None:
            updates["name"] = name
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
        Deletes a job from the database.
        
        Args:
            job_id: The job to update

        Raises:
            ValueError: If job is not found
        """
        stmt = delete(Jobs).where(Jobs.id == job_id)
        await self.db_session.execute(stmt)
