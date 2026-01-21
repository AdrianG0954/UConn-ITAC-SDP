from datetime import datetime
from dateutil.relativedelta import relativedelta

import os 
import json 

def load_jsons(json_dir: str):
    """ 
    Loads in jsons from Truth folder 
    
    Args:
        json_dir: String containing json directory path
    
    Returns:
        List contaning all jsons      
    """

    json_list = []
    # Walk for Json directory paty and load in json file
    for dirpath, dirnames, filenames in os.walk(json_dir):
        for file in filenames:
            if file.endswith(".json"):
                with open(f'{dirpath}/{file}', 'r') as f:
                    json_file = json.load(f) 
                    json_list.append(json_file)
    return json_list

def convert_to_date_objects(data: dict):
    """ 
    Converts billing period dates to datetime.date objects
    
    Args:
        data: Dictionary containing LLM outputs 
    
    Returns:
        Dictionary containing LLM outputs with billing period values as datetime.date objects     
    """
    
    # Convert billing_period_start_date to date objects for comparing 
    for file_name, file_info in data.items():
            for bill_id, bill_data in file_info.items():
                bill_data.parsed_bill['billing_period_start_date'] = datetime.strptime(bill_data.parsed_bill['billing_period_start_date'], "%m/%d/%Y").date()
                bill_data.parsed_bill['billing_period_end_date'] = datetime.strptime(bill_data.parsed_bill['billing_period_end_date'], "%m/%d/%Y").date()

    return data 

def filter_by_last_12_months(data: list):
    """ 
    Filters data by last 12 months
    
    Args:
        data: Sorted list containing LLM outputs
    
    Returns:
        List containing bills from last 12 months  
    """

    # Error handling 
    if data is None:
        return
    

    # Get most recent bill
    start_date = data[0][2].parsed_bill['billing_period_start_date']
    
    # Get time filter for 12 months 
    time_scale = start_date + relativedelta(months=12)

    # Binary search to find all dates within range
    left_idx = 0 
    right_idx = len(data) - 1
    boundary_idx = len(data)
    
    # Use binary search to get all bills within last 12 months
    while (left_idx <= right_idx):
        mid_idx = (left_idx + right_idx) // 2 
        if data[mid_idx][2].parsed_bill['billing_period_end_date'] <= time_scale:
            left_idx = mid_idx + 1
        else:
            boundary_idx = mid_idx
            right_idx = mid_idx - 1
    
    # Return filtered data
    return data[0:boundary_idx]
    

def convert_back_to_str(data: dict):
    """ 
    Convert billing period related keys back to strings
    
    Args:
        data: data: Dictionary containing LLM outputs 
    
    Returns:
        Dictionary containing LLM outputs with billing period values back to string type
    """
    
    # Convert billing_period_start_date to date objects for comparing 
    for file_name, file_info in data.items():
            for bill_id, bill_data in file_info.items():
                bill_data.parsed_bill['billing_period_start_date'] = datetime.strftime(bill_data.parsed_bill['billing_period_start_date'], "%m/%d/%Y")
                bill_data.parsed_bill['billing_period_end_date'] = datetime.strftime(bill_data.parsed_bill['billing_period_end_date'], "%m/%d/%Y")
    return data
               
       
if __name__ == '__main__':
    json_list = load_jsons(json_dir='Truth/Gas')
    convert_to_date_objects(json_list)
    json_list.sort(key=lambda x: (x['billing_period_start_date'],x['billing_period_end_date']))
    json_list=filter_by_last_12_months(json_list=json_list)  
    # For debugging purposes
    convert_back_to_str(json_list=json_list)

    for j in json_list:
        #print(json.dumps(j, indent=5))
        print({'billing_period_start_date': j['billing_period_start_date'], 'billing_period_end_date': j['billing_period_end_date']})
