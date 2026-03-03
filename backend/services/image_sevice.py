from uuid import UUID
from typing import Tuple
from io import BytesIO

from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import get_s3_client, get_bucket_name
from backend.services.helpers import get_image_object
from backend.repository.image_repository import ImageObjectsRepository

class ImageService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def retrieve_image_service(self, image_id: UUID) -> Tuple[str, bytes]:
        """
        Retrieves a pdf from object storage

        Args:
        - image_id (UUID): Specific image
        
        Returns
        - tuple[str, bytes]: A tuple containing the name of the pdf and the pdf contents in bytes
        """
        async with get_s3_client() as s3_client: 
            try:                
                image_object = await get_image_object(self.db_session, image_id=image_id)

                with BytesIO() as buffer:
                    await s3_client.download_fileobj(
                        Bucket=get_bucket_name(),
                        Key=image_object.object_key,
                        Fileobj=buffer
                    )
                    buffer.seek(0)
                    return image_object.pdf_name, buffer.getvalue()
            except Exception as e:
                print(f"Failed to retrieve image {image_id}: {str(e)}")
                raise 
