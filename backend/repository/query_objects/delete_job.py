from uuid import UUID
from asyncio import TaskGroup

from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import get_s3_client, get_bucket_name
from backend.repository.image_repository import ImageObjectsRepository
from backend.repository.job_repository import JobRepository

async def delete_job_query(db_session: AsyncSession, job_id: UUID) -> None:
    """
    Deletes a job and its associated data and images from S3.
    """
    image_repo = ImageObjectsRepository(db_session)
    job_repo = JobRepository(db_session)

    images = await image_repo.get_images_from_job_id(job_id)

    # we should never have a job with no images
    if not images:
        raise ValueError(f"No images found for job ID: {job_id}")
    
    async def delete_images(object_key: str, s3_client) -> None:
        try:
            await s3_client.delete_object(Bucket=get_bucket_name(), Key=object_key)
        except Exception as e:
            raise Exception(f"Failed to delete image with key {object_key} from S3: {str(e)}")

    try:
        # delete job (which also deletes image entries and bill entries)
        await job_repo.delete_job(job_id) 
    except Exception as e:
        print(f"Failed to delete job {job_id} from database: {str(e)}")
        raise Exception(f"Failed to delete job {job_id}: {str(e)}")

    try:
        async with get_s3_client() as s3_client:
            # Concurrently delete images from S3
            async with TaskGroup() as tg:
                for image in images:
                    tg.create_task(delete_images(image.object_key, s3_client))
    except Exception as e:
        # TODO logging (silent error)
        print(f"Error occurred while deleting images from S3: {str(e)}")
