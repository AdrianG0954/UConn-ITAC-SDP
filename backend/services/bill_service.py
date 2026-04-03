from uuid import UUID
from typing import List, Dict, Union

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from backend.endpoints.schemas import (
    AddBillRequest,
    ConfirmClassifiedBillRequest,
    ConfirmParsedBillRequest,
    GetBillResponse,
    GetBillsResponse,
)
from backend.models.bill_keywords import UtilityType
from backend.repository.bills_repository import BillsRepository
from backend.repository.image_repository import ImageObjectsRepository
from backend.repository.job_repository import JobRepository
from backend.services.helpers import create_bill
from backend.db_models.bills import BillStatusEnum


class BillService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def confirm_bills_service(
        self,
        job_id: UUID,
        req: Union[
            List[ConfirmClassifiedBillRequest], List[ConfirmParsedBillRequest]
        ],
    ):
        """
        Update parsed bills with confirmed bill type and splits, or confirmed parsed data.
        """
        to_confirm: List[Dict] = []
        for bill_data in req:
            if isinstance(bill_data, ConfirmClassifiedBillRequest):
                # Classification confirmation
                to_confirm.append({
                    "bill_id": bill_data.bill_id,
                    "page_start": bill_data.pages[0],
                    "page_end": bill_data.pages[1],
                    "bill_type_enum": UtilityType(bill_data.bill_type.lower()),
                    "status": BillStatusEnum.CONFIRMED,
                })
            else:
                # Parse confirmation
                to_confirm.append({
                    "bill_id": bill_data.bill_id,
                    "parsed_bill": bill_data.parsed_bill,
                    "status": BillStatusEnum.CONFIRMED,
                })

        await self.confirm_bills(job_id=job_id, confirmations=to_confirm)

    async def confirm_bills(self, job_id: UUID, confirmations: List[Dict]) -> None:
        try:
            repo = BillsRepository(self.db_session)

            bills = await repo.get_bills(
                job_id=job_id,
                bill_ids=[bill_data["bill_id"] for bill_data in confirmations],
            )
            if len(bills) != len(confirmations):
                raise ValueError("One or more bills to confirm not found.")
            
            await repo.confirm_bills(job_id=job_id, confirmations=confirmations)
            # Flush to raise any potential DB errors before returning.
            await self.db_session.flush()
        except Exception as e:
            # TODO: Logging
            print(f"Failed to confirm parsed bills: {str(e)}")
            raise e
    
    async def retrieve_bills_service(self, job_id: UUID) -> GetBillsResponse:
        """
        Returns every image_id for the job mapped to that image's bill IDs (possibly empty).
        Jobs with no bills (e.g. classification failed for all PDFs) still return 200.
        """
        try:
            job_repo = JobRepository(self.db_session)
            job = await job_repo.get_job(job_id)
            if not job:
                raise ValueError(f"Job ID {job_id} not found")

            image_repo = ImageObjectsRepository(self.db_session)
            images = await image_repo.get_images_from_job_id(job_id)
            images_sorted = sorted(images, key=lambda im: im.created_at)

            grouped: Dict[UUID, List[UUID]] = {img.id: [] for img in images_sorted}

            parsed_bills_repo = BillsRepository(self.db_session)
            parsed_bills = await parsed_bills_repo.get_all_bills(job_id)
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

    async def retrieve_bill_service(self, bill_id: UUID) -> GetBillResponse:
        """
        Gets a specfic bill from the bills table.
        """
        try:
            bill_repo = BillsRepository(self.db_session)
            bill_info = await bill_repo.get_bill(bill_id)
            if bill_info is None:
                raise ValueError(f"Bill ID {bill_id} not found")
            
            return GetBillResponse(
                page_start=bill_info.page_start, 
                page_end=bill_info.page_end,
                error_message=bill_info.error_message or "", 
                parsed_bill=bill_info.parsed_bill or {},
                status=bill_info.status, 
                bill_type=bill_info.bill_type_enum
            )
        except Exception as e:
            print(f"Failed to retrieve parsed bill: {str(e)}")
            raise 

    async def add_bill_service(self, req: AddBillRequest) -> UUID:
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
            bill_id = await create_bill(
                            db_session=self.db_session,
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

    async def delete_bill_service(self, bill_id: UUID) -> None:
        """
        Remove a bill with bill_id from bills table
        """
        try:
            bills_repo = BillsRepository(self.db_session)
            await bills_repo.delete_bill(bill_id) 
        except Exception as e:
            print(f"Failed to delete bill {bill_id}: {str(e)}")
            raise
