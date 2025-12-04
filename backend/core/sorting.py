from datetime import datetime
from dateutil.relativedelta import relativedelta

import os 
import json 


def load_jsons(json_dir: str):
    """ 
    Purpose: Loads in jsons from Truth folder 
    Input: String containing json directory path
    Output: List contaning all jsons     
    """

    json_list = []
    for dirpath, dirnames, filenames in os.walk(json_dir):
        for file in filenames:
            if file.endswith(".json"):
                with open(f'{dirpath}/{file}', 'r') as f:
                    json_file = json.load(f) 
                    # Convert billing_period_start_date to dateime objects for comparing 
                    json_file['billing_period_start_date'] = datetime.strptime(json_file['billing_period_start_date'], "%m/%d/%Y")
                    json_file['billing_period_end_date'] = datetime.strptime(json_file['billing_period_end_date'], "%m/%d/%Y")
                    json_list.append(json_file)

    return json_list



def sort(json_list: list):
    """ 
    Purpose: Sorts json list by billing_period_start_date
    Input: List containting list of jsons
    Output: None
    """

    print()
    print("------Sorting by datetime--------") 
    print()
    json_list.sort(key=lambda x: x['billing_period_start_date'])
    print("------Sorting finished--------")
    print()

def filter_by_last_12_months(json_list: list):
    """ 
    Purpose: Sorts json list by billing_period_start_date 
    Input: List containing json files
    Output: None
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
    
    # Filter json_list
    json_list = json_list[0:boundary_idx]

def convert_back_to_str(json_list: list):
    """
    Purpose: Convert billing period related keys back to strings
    Input: List containing jsons
    Output: None
    """
    for j in json_list:
        j['billing_period_start_date'] = datetime.strftime(j['billing_period_start_date'], "%m/%d/%Y")
        j['billing_period_end_date'] = datetime.strftime(j['billing_period_end_date'], "%m/%d/%Y")
               
    
       
if __name__ == '__main__':
    json_list = load_jsons(json_dir='../../Truth/Electric')

    sort(json_list=json_list)
    filter_by_last_12_months(json_list=json_list)  # Note: we do not return anything since we are modifying the argumented list which is mutable
   
    # For debugging purposes
    convert_back_to_str(json_list=json_list)

    for j in json_list:
        #print(json.dumps(j, indent=5))
        print((j['billing_period_start_date'], j['billing_period_end_date']))