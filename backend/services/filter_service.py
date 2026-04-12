from collections import defaultdict
from typing import List
from uuid import UUID 

from sqlalchemy.ext.asyncio import AsyncSession

from backend.repository.bills_repository import BillsRepository
from backend.repository.job_repository import JobRepository

from backend.core.filtering import convert_back_to_str, convert_to_date_objects, filter_by_last_12_months

class FilterService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def start_filtering(self, user_id: UUID, job_id: UUID) -> List[UUID]:
        """
        Uses functions from filtering.py to filter bills to last 12 months
        """

        # Make sure job exists
        job_repo = JobRepository(self.db_session)
        job = await job_repo.get_job(user_id, job_id)
        if not job:
            raise ValueError(f"Job ID {job_id} not found")
        
        bill_repo = BillsRepository(self.db_session)
        # Get all bills ffrom job
        bills = await bill_repo.get_all_bills(user_id, job_id)
        # If bills are empty return empty list 
        if not bills:
             return []

        # Make list grouping each bill's id, bill type and parsed_bill json
        bill_info = [(bill.id, bill.bill_type_enum, bill.parsed_bill) for bill in bills]

        # Create default dictionary to group bills by type and sort and filter their corresponding bills
        filtered_data = defaultdict(lambda: defaultdict(list))
        
        # Traverse parsed_bills to group all parsed_bill jsons by account number and then bill type
        for bill_id, bill_type, parsed_bill in bill_info:
             # Convert date keys to date objects
             convert_to_date_objects(parsed_bill)
             account_number = parsed_bill['account_number']
             filtered_data[account_number][bill_type].append({"parsed_bill": parsed_bill,
                                                              "bill_id": bill_id})
       
        # Create list to hold filtered bill ids
        output = []

        # Go through each account number and bill type and sort and then filter the bills
        for account_number, bill_type_group in filtered_data.items():
            for bill_type, parsed_list in bill_type_group.items():
                parsed_list.sort(key=lambda x: (x['parsed_bill']['billing_period_end_date'], x['parsed_bill']['billing_period_start_date']))
                filtered_bills = filter_by_last_12_months(parsed_list)
                # Populate output list with bill_ids that survived
                for data in filtered_bills:
                    bill_id = data['bill_id']
                    parsed_bill = data['parsed_bill']
                    convert_back_to_str(parsed_bill)
                    output.append(bill_id)            
        
        return output
