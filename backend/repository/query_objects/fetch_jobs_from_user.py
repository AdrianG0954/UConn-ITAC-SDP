from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_models.jobs import Jobs
from backend.db_models.users import Users

class FetchJobsFromUser:
    def __init__(self, user_id: UUID, db_session: AsyncSession):
        self.user_id = user_id
        self.db_session = db_session

    async def fetch(self):
        start = select(Jobs).where(Jobs.created_by == self.user_id)
        result = await self.db_session.execute(start) 
        job_objects = result.scalars().all()
        return [
            {
                "job_id": obj.id,
                "created_by": obj.created_by,
                "year": obj.year,
                "company_code": obj.company_code,
                "status": obj.status,
                "created_at": obj.created_at,
                "updated_at": obj.updated_at
            } for obj in job_objects
        ]