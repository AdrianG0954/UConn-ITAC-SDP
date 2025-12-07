from datetime import datetime
from dateutil.relativedelta import relativedelta

import os 
import json 

# TODO: Finalize what input should be when filtering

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

def convert_to_date_objects(date_list: list):
    """ 
    Converts billing period dates to datetime.date objects
    
    Args:
        date_list: List containing jsons 
    
    Returns:
        None (Modifies list in place)     
    """

    # Convert billing_period_start_date to date objects for comparing 
    for date in date_list:
        date['billing_period_start_date'] = datetime.strptime(date['billing_period_start_date'], "%m/%d/%Y").date()
        date['billing_period_end_date'] = datetime.strptime(date['billing_period_end_date'], "%m/%d/%Y").date()

def sort(json_list: list):
    """ 
    Sorts json_list by billing_period_start_date
    
    Args:
        json_list: List containing jsons 
    
    Returns:
        None (Modifies list in place)     
    """

    json_list.sort(key=lambda x: x['billing_period_start_date'])

def filter_by_last_12_months(json_list: list):
    """ 
    Filters json_list by last 12 months
    
    Args:
        json_list: List containing jsons 
    
    Returns:
        List containing bills from last 12 months    
    """

    # Error handling 
    if json_list is None:
        return
    
    # Get most recent bill
    start_date = json_list[0]['billing_period_start_date'] 

    # Get time filter for 12 months 
    time_scale = start_date + relativedelta(months=12)

    # Binary search to find all dates within range
    left_idx = 0 
    right_idx = len(json_list) - 1
    boundary_idx = len(json_list)
    
    # Use binary search to get all bills within last 12 months
    while (left_idx <= right_idx):
        mid_idx = (left_idx + right_idx) // 2 
        if json_list[mid_idx]['billing_period_end_date'] <= time_scale:
            left_idx = mid_idx + 1
        else:
            boundary_idx = mid_idx
            right_idx = mid_idx - 1
    
    # Return filtered json_list
    return json_list[0:boundary_idx]
    

def convert_back_to_str(json_list: list):
    """ 
    Convert billing period related keys back to strings
    
    Args:
        json_list: List containing jsons 
    
    Returns:
        None (Modifies list in place)     
    """
     
    for j in json_list:
        j['billing_period_start_date'] = datetime.strftime(j['billing_period_start_date'], "%m/%d/%Y")
        j['billing_period_end_date'] = datetime.strftime(j['billing_period_end_date'], "%m/%d/%Y")
               
       
if __name__ == '__main__':
    json_list = load_jsons(json_dir='Truth/Gas')
    convert_to_date_objects(json_list)
    sort(json_list=json_list)
    json_list=filter_by_last_12_months(json_list=json_list)  
    # For debugging purposes
    convert_back_to_str(json_list=json_list)

    for j in json_list:
        #print(json.dumps(j, indent=5))
        print({'billing_period_start_date': j['billing_period_start_date'], 'billing_period_end_date': j['billing_period_end_date']})