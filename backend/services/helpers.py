from uuid import UUID, uuid4
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.bill_keywords import UtilityType
from backend.repository.bills_repository import BillsRepository
from backend.repository.image_objects_repository import ImageObjectsRepository
from backend.repository.job_repository import JobRepository
from backend.db_models.jobs import Jobs
from backend.db_models.image_objects import ImageObjects
from backend.db_models.bills import Bills, BillStatusEnum

async def create_parsed_bill(
        db_session: AsyncSession,
        job_id: UUID, 
        image_id: UUID, 
        status: BillStatusEnum,
        bill_type_enum: Optional[UtilityType] = None, 
        page_start: Optional[int] = None, 
        page_end: Optional[int] = None,
        error_message: Optional[str] = None) -> UUID:
    """
    Creates a new parsed bill entry with the given parameters.

    TODO: should we follow the other functions pattern?
    """
    try:
        bill_id = uuid4()
        to_add = Bills(
            id=bill_id,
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
        return bill_id
    except Exception as e:
        raise 
    
async def update_parsed_bill(
        db_session: AsyncSession,
        parsed_bill_id: UUID, 
        status: BillStatusEnum, 
        bill_data: Optional[dict] = None
    ):
    """
    Updates the parsed bill entry.

    Args:
        parsed_bill_id: UUID of the parsed bill
        bill_data: JSON to be stored.
        status: New status for the parsed bill
    """
    repo = BillsRepository(db_session)
    await repo.update_bill(parsed_bill_id, Bills(
        parsed_bill=bill_data,
        status=status
    ))
    # to add when we have as-we-go updates
    # await db_session.commit()

async def update_job(db_session: AsyncSession, job_id: UUID, updates: Jobs) -> None:
    """
    Updates existing job using JobRepository.
    """
    try:
        await JobRepository(db_session).update_job(job_id, updates)

        # to add when we have as-we-go updates
        # await db_session.commit()
    except Exception as e:
        # TODO: Logging
        print(f"Failed to update job {job_id}: {str(e)}")
        raise

async def get_image_object(db_session: AsyncSession, image_id: UUID) -> ImageObjects:
    """
    Get an image object by its ID.
    """
    res = await ImageObjectsRepository(db_session).get_image_object(image_id) 
    if not res:
        raise ValueError(f"Image object with ID {image_id} not found")
    return res

async def update_bill(db_session: AsyncSession, parsed_bill_id: UUID, updates: Bills) -> None:
    try:
        await BillsRepository(db_session).update_bill(parsed_bill_id, updates)

        # to add when we have as-we-go updates
        # await db_session.commit()
    except Exception as e:
        # TODO: Logging
        print(f"Failed to update parsed bill {parsed_bill_id}: {str(e)}")
        raise
    