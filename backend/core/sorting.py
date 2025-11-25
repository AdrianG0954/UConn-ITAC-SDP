from datetime import datetime
from dateutil.relativedelta import relativedelta

import os 
import json 
import time 

"""
NOTES:
1. Need to sort by datetime cause even though string format will be gurantted to be the same we can have 
   instances  ["01/15/2024", "12/20/2023", "02/01/2024"] which will not sort sorrectly 


2. Do we convert every billing_period_start_date to datetime first and continue with filtering process 
   or do we only convert when neccessary?

   Think abou time

   UPDATE:
   DECIDED TO CONVERT EVERY BILL'S billing_period_start_date to datetime object cause we will need to compare with. 
   all the bills anyway
   

3. In binary search, make sure logic make sense (particullary checking end date)

4. In future might need to do it by account number here

"""

""" Load in jsons from Truth folder """
def load_jsons(json_dir: str):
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
    print()
    print("------Sorting by datetime--------") 
    print()
    json_list.sort(key=lambda x: x['billing_period_start_date'])
    print("------Sorting finished--------")
    print()

def filter_by_last_12_months(json_list: list):
    # Get most recent bill
    start_date = json_list[0]['billing_period_start_date'] 

    # Get time filter for 12 months 
    time_scale = start_date + relativedelta(months=12)

    # Binary search to find all dates within range
    left_idx = 0 
    right_idx = len(json_list) - 1

    # Use binary search to get all bills within last 12 months
    while (left_idx <= right_idx):
        mid_idx = (left_idx + right_idx) // 2 
        if json_list[mid_idx]['billing_period_end_date'] < time_scale:
            left_idx = mid_idx + 1
        elif json_list[mid_idx]['billing_period_end_date'] > time_scale:
            right_idx = mid_idx - 1
        else:
            break 
    
    # Filter json_list
    json_list = json_list[0:mid_idx+1]

def convert_back_to_str(json_list: list):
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


  

