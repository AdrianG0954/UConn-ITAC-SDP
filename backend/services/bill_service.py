from typing import List, Dict
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy.exc import IntegrityError

from backend.endpoints.schemas import ConfirmedBillInfo,GetBillsResponse, GetBillResponse, AddBillRequest
from backend.models.bill_keywords import UtilityType
from backend.repository.bills_repository import BillsRepository
from backend.services.helpers import create_parsed_bill
from backend.db_models.bills import BillStatusEnum

class BillService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def confirm_bills_service(self, req: List[ConfirmedBillInfo]):
        """
        Update parsed bills with confirmed bill type and splits.

        Args:
            req (ConfirmParsedBillsRequest): contains a mapping of bill IDs to their confirmed bill type and splits.
        
        Response:
            ConfirmParsedBillsResponse: states whether an error occurred during the update process.
        """
        to_update: List[Dict] = []
        for bill_data in req:

            to_update.append({
                "bill_id": bill_data.bill_id,
                "page_start": bill_data.pages[0],
                "page_end": bill_data.pages[1],
                "bill_type_enum": UtilityType(bill_data.bill_type.lower())
            })

        await self.confirm_bills(to_update)

    async def confirm_bills(self, updates: List[Dict]) -> None:
        try:
            repo = BillsRepository(self.db_session)
            await repo.confirm_bills(updates=updates)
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
        parsed_bills_repo = BillsRepository(self.db_session)
        try:
            parsed_bills = await parsed_bills_repo.get_bills(job_id)
            grouped = {}

            for bill in parsed_bills:
                image_id = bill.image_id
                bill_id = bill.id
                if image_id not in grouped:
                    grouped[image_id] = []

                grouped[image_id].append({"bill_id":bill_id})
            return GetBillsResponse(data=grouped)
        except ValueError as ve:
            # Logging
            print(f"Jobs object with ID {job_id} not found")
            raise ve
        except Exception as e:
            print("Failed to retrieve bills")
            raise e

    async def retrieve_bill_service(self, bill_id: UUID) -> GetBillResponse:
        """
        Args:
        - bill_id (UUID): Specific Job UUID 

        Returns:
        - GetBillResponse: Grabs page_start, page_end, error_message, and parsed_bill column values for the specific bill
        """
        try:
            bill_repo = BillsRepository(self.db_session)
            bill_info = await bill_repo.get_bill(bill_id)
            if not bill_info.error_message:
                bill_error_message = "" 
            if not bill_info.parsed_bill:
                bill_error_parsed_bill = {}
            
            return GetBillResponse(page_start=bill_info.page_start, page_end=bill_info.page_end, 
                                error_message=bill_error_message, parsed_bill=bill_error_parsed_bill,
                                status = bill_info.status, bill_type=bill_info.bill_type_enum
                                ) 
        except ValueError as ve:
            print(f"Bills object with ID {bill_id} not found")
            raise ve
        except Exception as e:
            print(f"Failed to retrieve bill ID {bill_id}")
            raise e
        
    async def add_bill_service(self, req: AddBillRequest) -> None:
        """
        Add a bill to bills table

         Args:
         - AddBillRequest: Information to create Bills object
        """

        try:
            job_id = req.job_id 
            image_id = req.image_id 
            status = BillStatusEnum.AWAITING_CONFIRMATION
            bill_type_enum = req.bill_type_enum 
            page_start = req.page_start 
            page_end = req.page_end 
            await create_parsed_bill(
                            db_session=self.db_session,
                            job_id=job_id,
                            image_id=image_id,
                            bill_type_enum=bill_type_enum,
                            status=status,
                            page_start=page_start,
                            page_end=page_end
                            )
            await self.db_session.flush()
        except Exception as e:
           # Logging
           print("Error adding bill")
           if isinstance(e, IntegrityError):
                print("Image ID or Job ID do not exist")
                raise ValueError("Image ID or Job ID do not exist")
           raise e

    async def delete_bill_service(self, bill_id: UUID) -> None:
        """
        Remove a bill with bill_id from bills table

        Args:
        - bill_id (UUID): The specific bill's id
        """
        try:
            bills_repo = BillsRepository(self.db_session)
            await bills_repo.delete_bill(bill_id)
        except ValueError as ve:
            print(f"Bills object with ID {bill_id} not found")
            raise ve
        except Exception as e:
            # Logging
            print("Error deleting bill")
            raise e
