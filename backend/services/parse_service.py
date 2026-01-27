import os
from concurrent.futures import ThreadPoolExecutor, as_completed

import json
from typing import Dict
from pathlib import Path
from collections import defaultdict

from backend.endpoints.schemas import ParseBillResponse, ParsedBillData
from backend.models.helpers import determine_bill_schema
from backend.core.bill_parser import process_pdf
from backend.core.config import DIRECTORY, MODEL, get_openai_client
from backend.core.filtering import convert_to_date_objects, convert_back_to_str, filter_by_last_12_months
from backend.models.bill_keywords import UtilityType

async def multithread(jobs: Dict) -> ParseBillResponse:
    """
    using multithreading, this code sends multiple requests to OpenAPI
    to parse bills concurrently.

    input: jobs to process (subject to change based on implementation) 

    Args:
        jobs: dict of bill types to list of pdf names (subject to change)
    
    Returns:
        parsed bills as dict of bill types to dict of pdf names to parsed data (subject to change)
    
    TODO:
        - implement error handling for failed requests
    """
    res = defaultdict(dict)
    with ThreadPoolExecutor(max_workers=10) as ex:
        futures = []
        future_to_metadata = {}

        for file_name, file_info in jobs.items():
            for bill_id, bill_data in file_info.items():
                splits = bill_data['split']
                bill_type = bill_data['bill_type']['name']

                try:
                    bill_type = UtilityType(bill_type)
                    bill_schema, bill_template = determine_bill_schema(bill_type)         
                except Exception as e:
                    # if we allow editing bill type, we can allow retry here.
                    res[file_name][bill_id] = ParsedBillData(error=True, bill_type=bill_type, retryable=False, parsed_bill=str(e))
                    continue
                
                # fetch pdf (mock object storage with local directory)
                pdf_path = Path(os.path.join(DIRECTORY, file_name))

                # extract text using the splits (maybe in the future use a cache?)
                text = process_pdf(pdf_path, pages=splits)
                
                future = ex.submit(parse_bill, text, bill_schema, bill_template)
                future_to_metadata[future] = (file_name, bill_id, bill_type)
                futures.append(future)
        
        for f in as_completed(futures):
            file_name, bill_id, bill_type = future_to_metadata[f]
            try:
                parsedBill = f.result()

                res[file_name][bill_id] = ParsedBillData(error=False, bill_type=bill_type, retryable=False, parsed_bill=parsedBill)
            except Exception as e:
                res[file_name][bill_id] = ParsedBillData(error=True, bill_type=bill_type, retryable=True, parsed_bill=str(e))
    
    # Filter the bills except if theres an error in which case res is returned unmodified
    res = filter_bills(res)
  
    return ParseBillResponse(data=res)

def filter_bills(res: dict):
    """
    Uses functions from filtering.py to filter bills to last 12 months

    Input: Dictionary containing the bills
    
    Returns: Dictionary containing filtered bills
    
      TODO:
        - implement error handling for failed requests
    """

    # Create default dictionary to group bills by type and sort and filter their corresponding bills
    filtered_data = defaultdict(list)

    # Populate filtered_data but first make sure bill_data's date keys are converted to date objects
    for file_name, file_info in res.items():
            for bill_id, bill_data in file_info.items():
                # Return bills with error and don't filter
                if bill_data.error:
                    return res 
                parsed_bill = bill_data.parsed_bill
                convert_to_date_objects(parsed_bill)
                filtered_data[bill_data.bill_type].append({"bill_data": bill_data,
                                                            "parsed_bill": parsed_bill,
                                                            "file_name": file_name, 
                                                            "bill_id": bill_id})


    # Create dictionary to hold the final schema to return which includes file_name and bill_id 
    output = defaultdict(dict)
    
    # Go through each bill type and sort and then filter the bills
    for parsed_data in filtered_data.values():
        parsed_data.sort(key=lambda x: (x['parsed_bill']['billing_period_start_date'],
                                        x['parsed_bill']['billing_period_end_date']))
        filter_by_last_12_months(parsed_data)

        # Populate output dictionary with file_name and bill_id keys
        for data in parsed_data:
            file_name = data['file_name'] 
            bill_id = data['bill_id']
            parsed_bill = data['parsed_bill']
            bill_data = data['bill_data']
            convert_back_to_str(parsed_bill)
            output[file_name][bill_id] = bill_data
        
   

    return output

def parse_bill(text, bill_schema, template):
    """
    Sends request to OpenAI to parse bill depending on Bill type.

    Args:
        text: extracted text from bill
        bill_schema: BaseModel schema for bill type
        template: prompt template for bill type

    Returns:
        parsed bill data as per schema

    TODO: 
        - error handling for OpenAI request failures/refused responses
    """
    try:
        result = get_openai_client().responses.parse(
            model=MODEL,
            input=[
                {"role": "system", "content": template},
                {"role": "user", "content": text},
            ],
            text_format=bill_schema
        )
    except Exception as e:
        raise e
    
    # need to address refused responses here
    if result.output_parsed is None:
        raise Exception("Failed to parse bill")

    return json.loads(result.output_parsed.json())   
