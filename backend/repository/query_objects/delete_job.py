from uuid import UUID
from asyncio import TaskGroup

from sqlalchemy.ext.asyncio import AsyncSession

from backend.repository.helpers import delete_images
from backend.config import get_async_s3_client
from backend.repository.image_repository import ImageObjectsRepository
from backend.repository.job_repository import JobRepository

async def delete_job_query(db_session: AsyncSession, user_id: UUID, job_id: UUID) -> None:
    """
    Deletes a job and its associated data and images from S3.
    """
    image_repo = ImageObjectsRepository(db_session)
    job_repo = JobRepository(db_session)

    images = await image_repo.get_images_from_job_id(user_id, job_id)

    # we should never have a job with no images
    if not images:
        raise ValueError(f"No images found for job ID: {job_id}")
    
    try:
        async with get_async_s3_client() as s3_client: #type: ignore (Pylance incorrectly flags)
            # Concurrently delete images from S3
            async with TaskGroup() as tg:
                for image in images:
                    tg.create_task(delete_images(s3_client, image.object_key))
    except Exception as e:
        raise Exception(f"Error occurred while deleting images from S3: {str(e)}")

    try:
        # delete job (which also deletes image entries and bill entries)
        await job_repo.delete_job(job_id) 
    except Exception as e:
        raise Exception(f"Failed to delete job {job_id} from database: {str(e)}")
