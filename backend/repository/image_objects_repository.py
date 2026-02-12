from uuid import uuid4, UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_models.image_objects import ImageObjects

class ImageObjectsRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def getImageObject(self, image_id: UUID):
        pass

    async def createImageObject(self, job_id: UUID, pdf_name: str, size_bytes: int, uploaded_by: UUID, object_key: str, checksum: str):
        new_image_object = ImageObjects(
            id=uuid4(),
            job_id=job_id,
            pdf_name=pdf_name,
            size_bytes=size_bytes,
            uploaded_by=uploaded_by,
            object_key=object_key,
            checksum=checksum
        )
        self.db_session.add(new_image_object)
        await self.db_session.commit()
        return new_image_object
        
    async def updateImageObject(self, image_id: UUID):
        pass

    async def deleteImageObject(self, image_id: UUID):
        pass
