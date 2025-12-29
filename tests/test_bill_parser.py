import os
import sys
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.core.bill_parser import (
    find_amount_due,
    find_account_number,
    determine_bill_split,
    find_page_numbers,
    find_bill_date,
)

def test_find_amount_due():
    """Test amount extraction with various formats"""
    assert find_amount_due("total amount due: $123.45") == "123.45"
    assert find_amount_due("amount due: $1,234.56") == "1234.56"
    assert find_amount_due("balance due: 456.78") == "456.78"
    assert find_amount_due("total amount due: $99.99") == "99.99"

    # Amounts with .00 cents
    assert find_amount_due("amount due: $123.00") == "123.00"
    assert find_amount_due("total due: 250.00") == "250.00"

    # Amounts without cents (should add .00)
    assert find_amount_due("amount due: $123") == "123"
    assert find_amount_due("amount due: 456") == "456"
    assert find_amount_due("total amount due: $1,000") == "1000"

    # Different spacing with dollar sign
    assert find_amount_due("amount due: $ 789.50") == "789.50"

    # No match cases
    assert find_amount_due("no payment info here") is None


def test_find_account_number():
    """Test account number extraction with various formats"""
    # Standard formats (digits only)
    assert find_account_number("account number: 1234567890 should ignore") == "1234567890"
    assert find_account_number("account #: 9876543210 123.00") == "9876543210"
    assert find_account_number("account no: 1111222233 $1000") == "1111222233"
    assert find_account_number("account number: 5555666677 1,000") == "5555666677"
    
    # Account numbers with hyphens
    assert find_account_number("account number: 111111-1233 ignore me") == "111111-1233"
    assert find_account_number("account #: 1234-5678 $10") == "1234-5678"
    assert find_account_number("account number: 5190-471-4045") == "5190-471-4045"
    assert find_account_number("account number 3501-6530-525 10/20/25") == "3501-6530-525"

    # Account numbers with spaces (very common format)
    assert find_account_number("account number: 5190 471 4045 not good") == "5190 471 4045"
    assert find_account_number("account #: 1111 2222 3333 XX/XX/XX") == "1111 2222 3333"
    assert find_account_number("account no: 9999 8888") == "9999 8888"

    # Account numbers with spaces around hyphens
    assert find_account_number("account number: 11111 - 123 ignore me") == "11111 - 123"
    assert find_account_number("account no: 9999 - 8888 12/25/26") == "9999 - 8888"
    
    # Multiline format (keyword on one line, value on next)
    multiline_text = """
        some text
        account number:
        123456789
        more text
    """
    assert find_account_number(multiline_text) == "123456789"
    
    # Multiline with spaces
    multiline_spaces = """
        header
        account #:
        5190 471 4045
        footer
    """
    assert find_account_number(multiline_spaces) == "5190 471 4045"
    
    # Account num variant (same line)
    assert find_account_number("account num: 5555-6666") == "5555-6666"
    
    # Account num multiline
    multiline_account_num = """
        header text
        account num
        1234 5678 9012 123.00
        Footer text
    """
    assert find_account_number(multiline_account_num) == "1234 5678 9012"
    
    multiline_num_colon = """
        text before
        account num:
        111-222-333 should ignore
        text after
    """
    assert find_account_number(multiline_num_colon) == "111-222-333"
    
    # No match cases
    assert find_account_number("no account info") is None

def test_find_page_numbers():
    assert find_page_numbers("page 1 of 4") == (1, 4)
    assert find_page_numbers("page  2 of 3") == (2, 3)
    assert find_page_numbers("page 3  of  5 should ignore me") == (3, 5)
    assert find_page_numbers("page 1 of 1 1,000") == (1, 1)
    assert find_page_numbers("no page info here") is None


def test_find_statement_date():
    assert find_bill_date("statement date: 01/15/2023 ignore me") == datetime(2023, 1, 15)
    assert find_bill_date("billing date:  12-31-2022 ") == datetime(2022, 12, 31)
    assert find_bill_date("invoice date: 3/5/21 $100.20") == datetime(2021, 3, 5)
    assert find_bill_date("bill date 07-04-2020 ") == datetime(2020, 7, 4)
    assert find_bill_date("date of statement  01-15-2023") == datetime(2023, 1, 15)
    assert find_bill_date("date of invoice: 12/31/2022") == datetime(2022, 12, 31)
    assert find_bill_date("no date here") is None
    
def test_determine_bill_split_first_page():
    # First page should never split
    split_info, amount, account, page_numbers, statement_date = determine_bill_split(
        "account number: 12345\namount due: $100.00",
        start_page=1, curr_page=1,
        prev_account_number=None, prev_amount_due=None,
        prev_page_numbers=None, prev_statement_date=None
    )
    assert split_info is None
    assert amount == "100.00"
    assert account == "12345"

def test_determine_bill_split_amount_changed():
    split_info, amount, account, page_numbers, statement_date = determine_bill_split(
        "account number: 12345\namount due: $200.00",
        start_page=1, curr_page=3,
        prev_account_number="12345", prev_amount_due="100.00",
        prev_page_numbers=None, prev_statement_date=None
    )
    assert split_info is not None
    assert split_info == (1, 2)
    assert amount == "200.00"


def test_determine_bill_split_same_values():
    split_info, amount, account, page_numbers, statement_date = determine_bill_split(
        "account number: 12345\namount due: $100.00",
        start_page=1, curr_page=3,
        prev_account_number="12345", prev_amount_due="100.00",
        prev_page_numbers=None, prev_statement_date=None
    )
    assert split_info is None


def test_determine_bill_split_account_changed():
    split_info, amount, account, page_numbers, statement_date = determine_bill_split(
        "account number: 67890\namount due: $100.00",
        start_page=1, curr_page=3,
        prev_account_number="12345", prev_amount_due="100.00",
        prev_page_numbers=None, prev_statement_date=None
    )
    assert split_info is not None
    assert split_info == (1, 2)

def test_determine_bill_split_page_numbers_changed():
    split_info, amount, account, page_numbers, statement_date = determine_bill_split(
        "account number: 12345\namount due: $100.00\npage 1 of 3",
        start_page=1, curr_page=3,
        prev_account_number="12345", prev_amount_due="100.00",
        prev_page_numbers=(1, 1), prev_statement_date=None
    )
    assert split_info is not None
    assert split_info == (1, 2)

def test_determine_bill_split_statement_date_changed():
    split_info, amount, account, page_numbers, statement_date = determine_bill_split(
        "account number: 12345\namount due: $100.00\nstatement date: 01/15/2023",
        start_page=1, curr_page=3,
        prev_account_number="123456", prev_amount_due="100.00",
        prev_page_numbers=None, prev_statement_date=datetime(2022, 12, 31)
    )
    assert split_info is not None
    assert split_info == (1, 2)
