from uuid import uuid4, UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_models.image_objects import ImageObjects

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
            checksum: str
    ) -> UUID:
        """
        Create a new image object in the database.

        Returns: ID for the created image object
        """
        image_object_id = uuid4()
        new_image_object = ImageObjects(
            id=image_object_id,
            job_id=job_id,
            pdf_name=pdf_name,
            size_bytes=size_bytes,
            uploaded_by=uploaded_by,
            object_key=object_key,
            checksum=checksum
        )
        self.db_session.add(new_image_object)

        return image_object_id

    async def get_image_object(self, image_id: UUID) -> ImageObjects:
        return await self.db_session.get(ImageObjects, image_id)
