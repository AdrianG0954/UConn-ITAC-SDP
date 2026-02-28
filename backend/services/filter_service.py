from collections import defaultdict
from backend.core.filtering import convert_back_to_str, convert_to_date_objects, filter_by_last_12_months
from backend.endpoints.schemas import FinalParsedBillData, FilterBillResponse

class FilterService:
    def __init__(self):
        pass

    def start_filtering(self, parsed_bills: dict):
        """
        Uses functions from filtering.py to filter bills to last 12 months

        Input: Dictionary containing the bills
        
        Returns: Dictionary containing filtered bills
        
        """
        # Create default dictionary to group bills by type and sort and filter their corresponding bills
        filtered_data = defaultdict(list)

        # Populate filtered_data but first make sure bill_data's date keys are converted to date objects
        for image_id, parsed_pdf_result in parsed_bills.items():
                for bill_id, bill_data in parsed_pdf_result['bills'].items():
                    parsed_bill = bill_data['parsed_bill']
                    bill_type = bill_data['bill_type']
                    page_splits = bill_data['page_splits']
                    convert_to_date_objects(parsed_bill)
                    filtered_data[bill_type].append({"parsed_bill": parsed_bill,
                                                    "image_id": image_id, 
                                                    "bill_id": bill_id,
                                                    "page_splits": page_splits
                                                    }
                                                    )
        # Create dictionary to hold the final schema to return which includes file_name and bill_id 
        output = defaultdict(dict)

            # Go through each bill type and sort and then filter the bills
        for bill_type, parsed_list in filtered_data.items():
            parsed_list.sort(key=lambda x: (x['parsed_bill']['billing_period_end_date'], x['parsed_bill']['billing_period_start_date']))
            filtered_data = filter_by_last_12_months(parsed_list)
            # Populate output dictionary with file_name and bill_id keys
            for data in filtered_data:
                image_id = data['image_id'] 
                bill_id = data['bill_id']
                page_splits = data['page_splits']
                parsed_bill = data['parsed_bill']
                convert_back_to_str(parsed_bill)
                output[image_id][bill_id] = FinalParsedBillData(bill_type=bill_type, page_splits=page_splits, parsed_bill=parsed_bill)
            
        return FilterBillResponse(data=output)
