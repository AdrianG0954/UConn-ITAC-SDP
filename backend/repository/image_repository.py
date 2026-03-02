from uuid import uuid4, UUID
from typing import Optional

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

    async def get_image_object(self, image_id: UUID) -> Optional[ImageObjects]:
        return await self.db_session.get(ImageObjects, image_id)
