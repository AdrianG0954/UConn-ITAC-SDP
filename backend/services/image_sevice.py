from sqlalchemy.ext.asyncio import AsyncSession

from uuid import UUID
from io import BytesIO

from backend.config import get_s3_client
from backend.repository.image_repository import ImageObjectsRepository

class ImageService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def retrieve_image_service(self, image_id: UUID) -> tuple[str, bytes]:
        """
        Retrieves a pdf from object storage

        Args:
        - image_id (UUID): Specific image
        
        Returns
        - tuple[str, bytes]: A tuple containing the name of the pdf and the pdf contents in bytes
        """
        async with get_s3_client() as s3_client: 
            try:
                image_object = await ImageObjectsRepository(self.db_session).get_image_object(image_id)
                if image_object is None:
                    raise ValueError(f"Image ID {image_id} was not found")
                with BytesIO() as buffer:
                    await s3_client.download_fileobj(
                        Bucket="sdp13-test",
                        Key=image_object.object_key,
                        Fileobj=buffer
                    )
                    buffer.seek(0)
                    return image_object.pdf_name, buffer.getvalue()
            except Exception as e:
                print(f"Failed to retrieve image object: {str(e)}")
                raise 
