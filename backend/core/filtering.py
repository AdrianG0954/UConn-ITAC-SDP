from datetime import datetime
from dateutil.relativedelta import relativedelta
from backend.endpoints.schemas import ParsedBillData

def convert_to_date_objects(parsed_bill: dict):
    """ 
    Converts billing period dates to datetime.date objects
    
    Args:
        parsed_bill: dict object containing LLM output
    
    Returns:
        None (Mutates bill_data in place with billing period values as datetime.date objects
    """
    
    # Convert billing_period_start_date to date objects for comparing 
    parsed_bill['billing_period_start_date'] = datetime.strptime(parsed_bill['billing_period_start_date'], "%m/%d/%Y").date()
    parsed_bill['billing_period_end_date'] = datetime.strptime(parsed_bill['billing_period_end_date'], "%m/%d/%Y").date()


def filter_by_last_12_months(data: list[dict]):
    """ 
    Filters data by last 12 months
    
    Args:
        data: Sorted list containing dicts with parsed bill data (We use 'parsed_bill' key from the dict)
    
    Returns:
        None (Mutates data in place where it filters data by slicing)
    """

    
    # Get most recent bill
    start_date = data[0]['parsed_bill']['billing_period_start_date']
    
    # Get time filter for 12 months 
    time_scale = start_date + relativedelta(months=12)

    # Binary search to find all dates within range
    left_idx = 0 
    right_idx = len(data) - 1
    boundary_idx = len(data)
    
    # Use binary search to get all bills within last 12 months
    while (left_idx <= right_idx):
        mid_idx = (left_idx + right_idx) // 2 
        if data[mid_idx]['parsed_bill']['billing_period_end_date'] <= time_scale:
            left_idx = mid_idx + 1
        else:
            boundary_idx = mid_idx
            right_idx = mid_idx - 1
    
    # Return filtered data
    data[:] = data[0:boundary_idx]
    

def convert_back_to_str(parsed_bill: dict):
    """ 
    Convert billing period related keys back to strings
    
    Args:
        parsed_bill: dict object containing LLM output 
    
    Returns:
        None (Mutates bill_data in place with billing period values back to string type
    """
    
    # Convert billing_period_start_date to date objects for comparing 
    parsed_bill['billing_period_start_date'] = datetime.strftime(parsed_bill['billing_period_start_date'], "%m/%d/%Y")
    parsed_bill['billing_period_end_date'] = datetime.strftime(parsed_bill['billing_period_end_date'], "%m/%d/%Y")
