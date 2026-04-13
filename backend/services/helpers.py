from uuid import UUID
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.bill_keywords import UtilityType
from backend.core.parsed_bill_order import normalize_parsed_bill_key_order
from backend.repository.bills_repository import BillsRepository
from backend.repository.image_repository import ImageObjectsRepository
from backend.repository.job_repository import JobRepository
from backend.repository.users_repository import UserRepository
from backend.db_models.jobs import JobStatusEnum
from backend.db_models.images import ImageObjects
from backend.db_models.bills import BillStatusEnum
from backend.db_models.users import Users

async def create_bill(
        db_session: AsyncSession,
        user_id: UUID,
        job_id: UUID, 
        image_id: UUID, 
        status: BillStatusEnum,
        bill_type_enum: Optional[UtilityType] = None, 
        bill_type_confidence: Optional[float] = None,
        page_start: Optional[int] = None, 
        page_end: Optional[int] = None,
        error_message: Optional[str] = None,
        parsed_bill: Optional[dict] = None
    ) -> UUID:
    """
    Creates a new parsed bill entry with the given parameters.
    """
    bill_id = await BillsRepository(db_session).create_bill(
        user_id=user_id,
        job_id=job_id,
        image_id=image_id,
        bill_type_enum=bill_type_enum,
        bill_type_confidence=bill_type_confidence,
        page_start=page_start,
        page_end=page_end,
        status=status,
        error_message=error_message,
        parsed_bill=parsed_bill,
    )
    await db_session.flush() # flush to raise any potential errors
    return bill_id
    
async def update_bill(
        db_session: AsyncSession,
        user_id: UUID,
        job_id: UUID,
        bill_id: UUID,
        status: Optional[BillStatusEnum] = None,
        bill_type_enum: Optional[UtilityType] = None,
        bill_type_confidence: Optional[float] = None,
        page_start: Optional[int] = None,
        page_end: Optional[int] = None,
        error_message: Optional[str] = None,
        parsed_bill: Optional[dict] = None,
    ):
    """Helper function that calls update bill in repo layer"""
    if parsed_bill is not None:
        parsed_bill = normalize_parsed_bill_key_order(parsed_bill)

    update_data = {}
    if status is not None:
        update_data["status"] = status
    if bill_type_enum is not None:
        update_data["bill_type_enum"] = bill_type_enum
    if bill_type_confidence is not None:
        update_data["bill_type_confidence"] = bill_type_confidence
    if page_start is not None:
        update_data["page_start"] = page_start
    if page_end is not None:
        update_data["page_end"] = page_end
    if error_message is not None:
        update_data["error_message"] = error_message
    if parsed_bill is not None:
        update_data["parsed_bill"] = parsed_bill
    if not update_data:
        return
    try: 
        repo = BillsRepository(db_session)
        
        res = await repo.update_bill(
            user_id=user_id,
            job_id=job_id,
            bill_id=bill_id,
            update_data=update_data
        )
        await db_session.flush()
        if res is None:
            raise ValueError(f"bill_id {bill_id} not found")
    except Exception as e:
        print(f"Failed to update bill {bill_id}: {str(e)}")
        raise

async def update_job(
        db_session: AsyncSession, 
        user_id: UUID,
        job_id: UUID, 
        name: Optional[str] = None,
        status: Optional[JobStatusEnum] = None, 
    ) -> None:
    """
    Updates existing job using JobRepository.
    """
    try:
        updated = await JobRepository(db_session).update_job(user_id=user_id, job_id=job_id, name=name, status=status)
        if updated is None:
            raise ValueError(f"Failed to update job: {job_id}")

        await db_session.flush() # flush to raise any potential errors
    except Exception as e:
        # TODO: Logging
        print(f"Failed to update job {job_id}: {str(e)}")
        raise

async def get_image_object(db_session: AsyncSession, user_id: UUID, image_id: UUID) -> ImageObjects:
    """
    Get an image object by its ID.
    """
    res = await ImageObjectsRepository(db_session).get_image_object(user_id=user_id, image_id=image_id) 
    if not res:
        raise ValueError(f"Image object with ID {image_id} not found")
    return res

async def get_required_user_by_id(db_session: AsyncSession, user_id: UUID) -> Users:
    """
    Get a user by ID and raise if it does not exist.
    """
    res = await UserRepository(db_session).get_user_by_id(user_id)
    if not res:
        # Log specific message 
        print(f"User with ID {user_id} does not exist")
        raise ValueError
    return res
