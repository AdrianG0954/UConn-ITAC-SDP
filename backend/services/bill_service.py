from uuid import UUID
from typing import List, Dict, Union

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from backend.endpoints.schemas import ConfirmClassifiedBillRequest, ConfirmParsedBillRequest, GetBillsResponse, GetBillResponse, AddBillRequest
from backend.models.bill_keywords import UtilityType
from backend.repository.bills_repository import BillsRepository, BillStatusEnum
from backend.services.helpers import create_bill
from backend.db_models.bills import BillStatusEnum

class BillService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def confirm_bills_service(self, job_id: UUID, req: Union[List[ConfirmClassifiedBillRequest], List[ConfirmParsedBillRequest]]):
        """
        Update parsed bills with confirmed bill type and splits, or confirmed parsed data.

        Args:
            req: List of ConfirmClassifiedBillRequest (for classification) or ConfirmParsedBillRequest (for parsed data)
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
                    "status": BillStatusEnum.CONFIRMED
                })
            else:
                # Parse confirmation
                to_confirm.append({
                    "bill_id": bill_data.bill_id,
                    "parsed_bill": bill_data.parsed_bill,
                    "status": BillStatusEnum.CONFIRMED
                })

        await self.confirm_bills(job_id=job_id, confirmations=to_confirm)

    async def confirm_bills(self, job_id: UUID, confirmations: List[Dict]) -> None:
        try:
            repo = BillsRepository(self.db_session)

            bills = await repo.get_bills(job_id=job_id, bill_ids=[bill_data["bill_id"] for bill_data in confirmations])
            if len(bills) != len(confirmations):
                raise ValueError("One or more parsed bills not found.")
            
            await repo.confirm_bills(job_id=job_id, confirmations=confirmations)
            await self.db_session.flush() # flush to raise any potential errors
        except Exception as e:
            # TODO: Logging
            print(f"Failed to confirm parsed bills: {str(e)}")
            raise e
    
    async def retrieve_bills_service(self, job_id: UUID)-> GetBillsResponse:
        """
        Gets all parsed_bill's id's and status's pertaining to a specific Job using ParsedBillsRepository

        Args:
            - job_id: UUID of job

        Returns:
            - GetBillsResponse: A list of all parsed_bill ids grouped by image_id
        """
        try:
            parsed_bills_repo = BillsRepository(self.db_session)
            parsed_bills = await parsed_bills_repo.get_all_bills(job_id)
            if not parsed_bills:
                raise ValueError(f"Job ID {job_id} not found or has no parsed bills.")
            
            grouped = {}
            for bill in parsed_bills:
                image_id = bill.image_id
                bill_id = bill.id
                if image_id not in grouped:
                    grouped[image_id] = []
                grouped[image_id].append(bill_id)
            return GetBillsResponse(data=grouped)
        except Exception as e:
            print(f"Failed to retrieve parsed bills: {str(e)}")
            raise

    async def retrieve_bill_service(self, bill_id: UUID) -> GetBillResponse:
        """
        Args:
        - bill_id (UUID): Specific Job UUID 

        Returns:
        - GetBillResponse: Grabs information from the specific bill
        """
        try:
            bill_repo = BillsRepository(self.db_session)
            bill_info = await bill_repo.get_bill(bill_id)
            if bill_info is None:
                raise ValueError(f"Bill ID {bill_id} not found")
            if not bill_info.error_message:
                bill_info.error_message = "" 
            if not bill_info.parsed_bill:
                bill_info.parsed_bill = {}
            
            return GetBillResponse(
                page_start=bill_info.page_start, 
                page_end=bill_info.page_end,
                error_message=bill_info.error_message, 
                parsed_bill=bill_info.parsed_bill,
                status=bill_info.status, 
                bill_type=bill_info.bill_type_enum
            )
        except Exception as e:
            print(f"Failed to retrieve parsed bill: {str(e)}")
            raise 

    async def add_bill_service(self, req: AddBillRequest) -> UUID:
        """
        Add a bill to bills table

         Args:
         - AddBillRequest: Information to create Bills object

         Returns:
         - UUID: Bill ID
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

        Args:
        - bill_id (UUID): The specific bill's id
        """
        try:
            bills_repo = BillsRepository(self.db_session)
            await bills_repo.delete_bill(bill_id) 
        except Exception as e:
            print(f"Failed to delete bill {bill_id}: {str(e)}")
            raise
