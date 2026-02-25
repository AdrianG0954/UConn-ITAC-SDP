from uuid import UUID
from io import BytesIO
from backend.services.helpers import get_image_object
from backend.config import get_s3_client

async def retrieve_image_service(image_id: UUID) -> tuple[str, bytes]:
    """
    Retrieves a pdf from object storage

    Args:
    - image_id (UUID): Specific image
    
    Returns
    - tuple[str, bytes]: A tuple containing the name of the pdf and the pdf contents in bytes
    """
    async with get_s3_client() as s3_client: 
        image_object = await get_image_object(image_id)
        with BytesIO() as buffer:
            await s3_client.download_fileobj(
                Bucket="sdp13-test",
                Key=image_object.object_key,
                Fileobj=buffer
            )
            buffer.seek(0)
            return image_object.pdf_name, buffer.getvalue()
