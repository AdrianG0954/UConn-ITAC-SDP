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
        filtered_data: List containing filtered parsed build data
    """
    
    # Extract most recent bill 
    most_recent_bill = data[-1] 
    most_recent_bill_end = most_recent_bill['parsed_bill']['billing_period_end_date']

    # Subtract 12 months from most recent bill to get 12 month window 
    twelve_months_from_end = most_recent_bill_end - relativedelta(months=12) 

    # Get cutoff month and year
    cutoff_month = twelve_months_from_end.month
    cutoff_year = twelve_months_from_end.year

    # Include bills where (year, month) > (cutoff_year, cutoff_month)
    filtered_data = [
        bill for bill in data
        if (bill['parsed_bill']['billing_period_end_date'].year, bill['parsed_bill']['billing_period_end_date'].month) > 
        (cutoff_year, cutoff_month)]
    
    # Return filtered data
    return filtered_data
    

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

