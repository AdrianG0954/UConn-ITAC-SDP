from uuid import UUID
from typing import Optional

from backend.repository.config import get_db_session
from backend.models.bill_keywords import UtilityType
from backend.repository.parsed_bills_repository import BillsRepository
from backend.repository.image_objects_repository import ImageObjectsRepository
from backend.repository.job_repository import JobRepository
from backend.db_models.jobs import Jobs
from backend.db_models.image_objects import ImageObjects
from backend.db_models.bills import Bills, BillStatusEnum

async def create_parsed_bill(
        job_id: UUID, 
        image_id: UUID, 
        bill_type_enum: Optional[UtilityType] = None, 
        page_start: Optional[int] = None, 
        page_end: Optional[int] = None,
        status: BillStatusEnum = BillStatusEnum.AWAITING_CONFIRMATION,
        error_message: Optional[str] = None) -> None:
    """
    Creates a new parsed bill entry with the given parameters.

    TODO: should we follow the other functions pattern?
    """
    try:
        async with get_db_session() as db_session:
            to_add = Bills(
                job_id=job_id,
                image_id=image_id,
                bill_type_enum=bill_type_enum,
                page_start=page_start,
                page_end=page_end,
                status=status,
                error_message=error_message
            )
            await BillsRepository(db_session).create_bill(
                to_add=to_add
            )

    except Exception as e:
        # TODO: Logging
        print(f"Failed to create parsed bill for image {image_id} for job {job_id}: {str(e)}")
        raise e
    
async def update_parsed_bill(parsed_bill_id: UUID, status: BillStatusEnum, bill_data: Optional[dict] = None):
    """
    Updates the parsed bill entry.

    Args:
        parsed_bill_id: UUID of the parsed bill
        bill_data: JSON to be stored.
        status: New status for the parsed bill
    """
    async with get_db_session() as session:
        repo = BillsRepository(session)
        await repo.update_bill(parsed_bill_id, Bills(
            parsed_bill=bill_data,
            status=status
        ))

async def update_job(job_id: UUID, updates: Jobs) -> None:
    """
    Updates existing job using JobRepository.
    """
    try:
        async with get_db_session() as db_session:
            await JobRepository(db_session).update_job(job_id, updates)
    except Exception as e:
        # TODO: Logging
        print(f"Failed to update job {job_id}: {str(e)}")
        raise e

async def get_image_object(image_id: UUID) -> ImageObjects:
    """
    Get an image object by its ID.
    """
    async with get_db_session() as db_session:
        res = await ImageObjectsRepository(db_session).get_image_object(image_id) 
        if not res:
            raise ValueError(f"Image object with ID {image_id} not found")
        return res

async def update_bill(parsed_bill_id: UUID, updates: Bills) -> None:
    try:
        async with get_db_session() as db_session:
            await BillsRepository(db_session).update_bill(parsed_bill_id, updates)
    except Exception as e:
        # TODO: Logging
        print(f"Failed to update parsed bill {parsed_bill_id}: {str(e)}")
        raise e