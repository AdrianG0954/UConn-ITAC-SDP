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
                    res[file_name][bill_id] = ParsedBillData(error=True, retryable=False, parsed_bill=str(e))
                    continue

                # fetch pdf (mock object storage with local directory)
                pdf_path = Path(os.path.join(DIRECTORY, file_name))

                # extract text using the splits (maybe in the future use a cache?)
                text = process_pdf(pdf_path, pages=splits)

                future = ex.submit(parse_bill, text, bill_schema, bill_template)
                future_to_metadata[future] = (file_name, bill_id)
                futures.append(future)
        
        for f in as_completed(futures):
            file_name, bill_id = future_to_metadata[f]
            try:
                parsedBill = f.result()

                res[file_name][bill_id] = ParsedBillData(error=False, retryable=False, parsed_bill=parsedBill)
            except Exception as e:
                res[file_name][bill_id] = ParsedBillData(error=True, retryable=True, parsed_bill=str(e))
    
    # Filter the bills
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

    # Create list to store references to file_name, bill_id and the bill_data
    # NOTE: Need list for binary search so in order to be able to do that and keep original structure we use a list that
    #       holds tuples where 0th element is pdf_name, 1th element is bill_id, and 2nd element is the bill data which is a 
    #       ParsedBillData object
    temp_list = []
    for file_name, file_info in res.items():
        for bill_id, bill_data in file_info.items():
            # TODO Need to get rid of or do more with errors
            if bill_data.error:
                continue
            # Convert billing period values to date objects
            convert_to_date_objects(bill_data)
            # Keep reference to file_name and bill_id for rebuilding later
            temp_list.append((file_name, bill_id, bill_data))
    
    # Sort the list by billing dates
    temp_list.sort(key=lambda x: (x[2].parsed_bill['billing_period_start_date'],
                                  x[2].parsed_bill['billing_period_end_date']))

    # Filter the list
    first_bill = temp_list[0][2]
    filter_by_last_12_months(first_bill, temp_list)

    # Recreate res with filtered bills
    sorted_res = {}
    for file_name, bill_id, bill_data  in temp_list:
        # Convert billing period values back to strings
        convert_back_to_str(bill_data)
        if file_name not in sorted_res:
            sorted_res[file_name] = {}
        sorted_res[file_name][bill_id] = bill_data

    return sorted_res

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
