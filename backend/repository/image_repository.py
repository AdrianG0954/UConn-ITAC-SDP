from uuid import uuid4, UUID
from typing import Optional, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_models.images import ImageObjects

class ImageObjectsRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create_image_object(
            self, 
            job_id: UUID, 
            pdf_name: str, 
            size_bytes: int, 
            uploaded_by: UUID, 
            object_key: str, 
    ) -> UUID:
        """
        Create a new image object in the database.

        Returns: ID for the created image object
        """
        image_id = uuid4()
        new_image_object = ImageObjects(
            id=image_id,
            job_id=job_id,
            pdf_name=pdf_name,
            size_bytes=size_bytes,
            uploaded_by=uploaded_by,
            object_key=object_key,
        )
        self.db_session.add(new_image_object)

        return image_id

    async def get_image_object(self, user_id: UUID, image_id: UUID) -> Optional[ImageObjects]:
        stmt = select(ImageObjects).where(ImageObjects.id == image_id, ImageObjects.uploaded_by == user_id)
        result = await self.db_session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_images_from_job_id(self, user_id: UUID, job_id: UUID) -> List[ImageObjects]:
        stmt = select(ImageObjects).where(ImageObjects.job_id == job_id, ImageObjects.uploaded_by == user_id)
        result = await self.db_session.execute(stmt)
        return list(result.scalars().all())

    async def get_images(self, user_id: UUID, image_ids: List[UUID]) -> List[ImageObjects]:
        stmt = select(ImageObjects).where(ImageObjects.id.in_(image_ids), ImageObjects.uploaded_by == user_id)
        result = await self.db_session.execute(stmt)
        return list(result.scalars().all())
