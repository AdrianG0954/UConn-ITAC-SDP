from uuid import uuid4, UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.db_models.jobs import Jobs, JobStatusEnum
from backend.db_models.users import Users
from backend.endpoints.schemas import GetJobsQueryParams, SortDirection

class JobRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create_job(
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
    
    async def get_jobs(self, user_id: UUID, query_params: GetJobsQueryParams) -> list[Jobs]:
        """
        Get all Job entries for a user_id and potentially filter them
        
        Args:
            user_id: The user's id
            query_params: Contains all query params for filtering and sorting Jobs table

        Returns: 
            list[Jobs]: List of Jobs objects belonging to user_id
        
        Raises:
            ValueError: If user is not found
        """
        # Validate user exists first
        existing_user = await self.db_session.get(Users, user_id)
        if not existing_user:
            raise ValueError(f"User {user_id} not found")
        
        # Retrieve Jobs for user_id
        query = select(Jobs).where(Jobs.created_by == user_id)

        # Filter by status if it is in query param
        if query_params.filter_status:
            query = query.where(Jobs.status == query_params.filter_status.value) 
        
        # Sort by sort_by value and sort_direction if it is in query param
        if query_params.sort_by and query_params.sort_direction:
            job_column = getattr(Jobs, query_params.sort_by.value)
            if query_params.sort_direction == SortDirection.ASC:
                query = query.order_by(job_column.asc())
            else:
                query = query.order_by(job_column.desc())

        result = await self.db_session.execute(query) 
        job_objects = result.scalars().all()
        return job_objects

    async def update_job(self, job_id: UUID, updates: Jobs) -> None:
        """
        Update job fields. Only non-None fields in 'updates' will be applied.
        
        Args:
            job_id: The job to update
            updates: Jobs object with fields to update (None fields are ignored)
        
        Raises:
            ValueError: If job is not found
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

    async def delete_job(self, job_id: UUID) -> None:
        """
        Deletes a job from the database.
        
        Args:
            job_id: The job to update

        Raises:
            ValueError: If job is not found
        """
        job = await self.db_session.get(Jobs, job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
            
        await self.db_session.delete(job)
