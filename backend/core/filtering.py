from datetime import datetime
from dateutil.relativedelta import relativedelta
from backend.endpoints.schemas import ParsedBillData

def convert_to_date_objects(bill_data: ParsedBillData):
    """ 
    Converts billing period dates to datetime.date objects
    
    Args:
        bill_data: ParsedBillData object containing LLM output
    
    Returns:
        None (Mutates bill_data in place with billing period values as datetime.date objects
    """
    
    # Convert billing_period_start_date to date objects for comparing 
    bill_data.parsed_bill['billing_period_start_date'] = datetime.strptime(bill_data.parsed_bill['billing_period_start_date'], "%m/%d/%Y").date()
    bill_data.parsed_bill['billing_period_end_date'] = datetime.strptime(bill_data.parsed_bill['billing_period_end_date'], "%m/%d/%Y").date()


def filter_by_last_12_months(data: list[tuple[str,str,ParsedBillData]]):
    """ 
    Filters data by last 12 months
    
    Args:
        data: Sorted list containing tuple if pdf_name, bil_id and ParssedBillData object containing the bill data
    
    Returns:
        Filtered list
    """

    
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
    

def convert_back_to_str(bill_data: ParsedBillData):
    """ 
    Convert billing period related keys back to strings
    
    Args:
        bill_data: ParsedBillData object containing LLM output
    
    Returns:
        None (Mutates bill_data in place with billing period values back to string type
    """
    
    # Convert billing_period_start_date to date objects for comparing 
    bill_data.parsed_bill['billing_period_start_date'] = datetime.strftime(bill_data.parsed_bill['billing_period_start_date'], "%m/%d/%Y")
    bill_data.parsed_bill['billing_period_end_date'] = datetime.strftime(bill_data.parsed_bill['billing_period_end_date'], "%m/%d/%Y")
