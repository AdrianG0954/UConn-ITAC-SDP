from uuid import UUID

from sqlalchemy import select
from pydantic import Field, BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_models.image_objects import ImageObjects

class FetchImagesFromJob:
    def __init__(self, job_id: UUID, db_session: AsyncSession, filters=None, sort=None):
        self.job_id = job_id
        self.db_session = db_session
        self.filters = filters
        self.sort = sort
    
    async def fetch(self):
        
        stmt = select(ImageObjects).where(ImageObjects.job_id == self.job_id)
        result = await self.db_session.execute(stmt)
        image_objects = result.scalars().all()
        return [
            {
                "job_id": obj.job_id,
                "pdf_name": obj.pdf_name,
                "size_bytes": obj.size_bytes,
                "uploaded_by": obj.uploaded_by,
                "object_key": obj.object_key,
                "checksum": obj.checksum
            } for obj in image_objects
        ]
        