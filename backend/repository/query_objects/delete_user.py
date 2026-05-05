from uuid import UUID
from asyncio import TaskGroup

from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import get_async_s3_client
from backend.endpoints.schemas import GetJobsQueryParams
from backend.repository.helpers import delete_images
from backend.repository.users_repository import UserRepository
from backend.repository.image_repository import ImageObjectsRepository
from backend.repository.job_repository import JobRepository

async def delete_user_query(db_session: AsyncSession, user_id: UUID) -> None:
    """
    Deletes a user and its associated data and images from S3.
    """
    user_repo = UserRepository(db_session)
    image_repo = ImageObjectsRepository(db_session)
    job_repo = JobRepository(db_session)

    jobs = await job_repo.get_jobs(user_id, GetJobsQueryParams(filter_status=None, sort_by=None, sort_direction=None))
    # If there are no jobs associated with a user, then there is no need to delete the s3 images
    if jobs:
            try:
                async with get_async_s3_client() as s3_client: #type: ignore (Pylance incorrectly flags)
                    # Concurrently delete images from S3
                    async with TaskGroup() as tg:
                         for job in jobs:
                            images = await image_repo.get_images_from_job_id(user_id, job.id)
                            for image in images:
                                tg.create_task(delete_images(s3_client, image.object_key))
            except Exception as e:
                    print(f"Error occurred while deleting images from S3: {str(e)}")
                    raise 

    # If we make it here then we know all s3 images got deleted and won't have dangling images with no ids, so it's safe to deleet the user and the resulting job and image ids
    try:
        await user_repo.delete_user(user_id)
    except Exception as e:
        print(f"Failed to delete User with ID {user_id}: {str(e)}")
        raise 
