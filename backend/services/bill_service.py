
from uuid import UUID
from typing import List, Dict

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from backend.endpoints.schemas import (
    AddBillRequest,
    GetBillResponse,
    GetBillsResponse,
    ParsedBillValidation,
    UpdateBillRequest,
)
from backend.core.parsed_bill_order import normalize_parsed_bill_key_order
from backend.core.parsed_bill_validation import compute_parsed_bill_validation
from backend.repository.bills_repository import BillsRepository
from backend.repository.image_repository import ImageObjectsRepository
from backend.repository.job_repository import JobRepository
from backend.services.helpers import create_bill, update_bill
from backend.db_models.bills import BillStatusEnum
from backend.db_models.users import Users


class BillService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
        self.bill_repo = BillsRepository(db_session)
        self.job_repo = JobRepository(db_session)
        self.image_repo = ImageObjectsRepository(db_session)

    
    async def retrieve_bills_service(self, user: Users, job_id: UUID) -> GetBillsResponse:
        """
        Returns every image_id for the job mapped to that image's bill IDs (possibly empty).
        Jobs with no bills (e.g. classification failed for all PDFs) still return 200.
        """
        try:
            job = await self.job_repo.get_job(user_id=user.id, job_id=job_id)
            if not job:
                raise ValueError(f"Job ID {job_id} not found")

            images = await self.image_repo.get_images_from_job_id(user_id=user.id, job_id=job_id)
            images_sorted = sorted(images, key=lambda im: im.created_at)

            grouped: Dict[UUID, List[UUID]] = {img.id: [] for img in images_sorted}

            parsed_bills = await self.bill_repo.get_all_bills(user_id=user.id, job_id=job_id)
            for bill in parsed_bills:
                image_id = bill.image_id
                if image_id not in grouped:
                    grouped[image_id] = []
                grouped[image_id].append(bill.id)

            return GetBillsResponse(data=grouped)
        except ValueError:
            raise
        except Exception as e:
            print(f"Failed to retrieve parsed bills: {str(e)}")
            raise


    async def retrieve_bill_service(self, user: Users, bill_id: UUID) -> GetBillResponse:
        """
        Gets a specfic bill from the bills table.
        """
        try:
            bill_info = await self.bill_repo.get_bill(user_id=user.id, bill_id=bill_id)
            if bill_info is None:
                raise ValueError(f"Bill ID {bill_id} not found")
            
            pb = bill_info.parsed_bill or {}
            ordered_pb = normalize_parsed_bill_key_order(pb) or {}
            validation = ParsedBillValidation.model_validate(
                compute_parsed_bill_validation(
                    ordered_pb,
                    bill_info.bill_type_enum,
                )
            )
            return GetBillResponse(
                page_start=bill_info.page_start,
                page_end=bill_info.page_end,
                error_message=bill_info.error_message or "",
                parsed_bill=ordered_pb,
                status=bill_info.status,
                bill_type=bill_info.bill_type_enum,
                bill_type_confidence=bill_info.bill_type_confidence,
                parsed_bill_validation=validation,
            )
        except Exception as e:
            print(f"Failed to retrieve parsed bill: {str(e)}")
            raise 


    async def add_bill_service(self, user: Users, req: AddBillRequest) -> UUID:
        """
        Adds a bill to bills table
        """
        job_id = req.job_id 
        image_id = req.image_id 
        status = BillStatusEnum.AWAITING_CONFIRMATION
        bill_type_enum = req.bill_type_enum 
        page_start = req.page_start 
        page_end = req.page_end 
        try:    
            job = await self.job_repo.get_job(user_id=user.id, job_id=job_id)
            if not job:
                raise ValueError(f"Job ID {job_id} not found")

            image_obj = await self.image_repo.get_image_object(user_id=user.id, image_id=image_id)
            if not image_obj or image_obj.job_id != job_id:
                raise ValueError(f"Image ID: {image_id} or Job ID: {job_id} do not exist")

            bill_id = await create_bill(
                            db_session=self.db_session,
                            user_id=user.id,
                            job_id=job_id,
                            image_id=image_id,
                            bill_type_enum=bill_type_enum,
                            status=status,
                            page_start=page_start,
                            page_end=page_end
                    )
            return bill_id
        except Exception as e:
           # TODO: Logging
           print(f"Failed to add bill for job {job_id}: {str(e)}")
           if isinstance(e, IntegrityError):
                print(f"Image ID: {image_id} or Job ID: {job_id} do not exist")
                raise ValueError(f"Image ID: {image_id} or Job ID: {job_id} do not exist")
           raise
    

    async def update_bill_service(self, user: Users, job_id: UUID, bill_id: UUID, req: UpdateBillRequest) -> None:
        """
        Updates a bills data (bill type, page splits, and parsed json)
        """
        try:
            job = await self.job_repo.get_job(user_id=user.id, job_id=job_id)
            if not job:
                raise ValueError(f"Job ID {job_id} not found")

            # Handle bill_split tuple -> page_start, page_end
            page_start = None
            page_end = None
            if req.bill_split is not None:
                page_start, page_end = req.bill_split
            
            await update_bill(
                db_session=self.db_session,
                user_id=user.id,
                job_id=job_id,
                bill_id=bill_id,
                status=req.bill_status,
                bill_type_enum=req.bill_type_enum,
                bill_type_confidence=req.bill_type_confidence,
                page_start=page_start,
                page_end=page_end,
                parsed_bill=req.parsed_bill,
            )
        except Exception as e:
            print(f"Failed to update bill {bill_id}: {str(e)}")
            raise


    async def delete_bill_service(self, user: Users, bill_id: UUID) -> None:
        """
        Remove a bill with bill_id from bills table
        """
        try:
            deleted = await self.bill_repo.delete_bill(user_id=user.id, bill_id=bill_id)
            if not deleted:
                raise ValueError(f"Bill ID {bill_id} not found")
        except Exception as e:
            print(f"Failed to delete bill {bill_id}: {str(e)}")
            raise
