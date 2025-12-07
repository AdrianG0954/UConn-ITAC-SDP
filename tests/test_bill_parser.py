"""
Simple unit tests for bill_parser.py - only testing functions that don't use OpenAI
Run with: pytest Tests/test_bill_parser.py -v
"""

import os
import sys
import pytest

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.core.bill_parser import (
    find_amount_due,
    find_account_number,
    determine_bill_split,
)
from PIL import Image


def test_find_amount_due():
    """Test amount extraction with various formats"""
    assert find_amount_due("Total Amount Due: $123.45") == "123.45"
    assert find_amount_due("Amount Due: $1,234.56") == "1234.56"
    assert find_amount_due("Balance Due: 456.78") == "456.78"
    assert find_amount_due("TOTAL AMOUNT DUE: $99.99") == "99.99"
    
    # Amounts with .00 cents
    assert find_amount_due("Amount Due: $123.00") == "123.00"
    assert find_amount_due("Total Due: 250.00") == "250.00"
    
    # Amounts without cents (should add .00)
    assert find_amount_due("Amount Due: $123") == "123.00"
    assert find_amount_due("Amount Due: 456") == "456.00"
    assert find_amount_due("Total Amount Due: $1,000") == "1000.00"
    
    # Different spacing with dollar sign
    assert find_amount_due("Amount Due: $ 789.50") == "789.50"
    
    # No match cases
    assert find_amount_due("No payment info here") is None


def test_find_account_number():
    """Test account number extraction with various formats"""
    # Standard formats (digits only)
    assert find_account_number("Account Number: 1234567890 should ignore") == "1234567890"
    assert find_account_number("Account #: 9876543210 123.00") == "9876543210"
    assert find_account_number("Account No: 1111222233 $1000") == "1111222233"
    assert find_account_number("ACCOUNT NUMBER: 5555666677 1,000") == "5555666677"
    
    # Account numbers with hyphens
    assert find_account_number("Account Number: 111111-1233 ignore me") == "111111-1233"
    assert find_account_number("Account #: 1234-5678 $10") == "1234-5678"
    assert find_account_number("Account Number: 5190-471-4045") == "5190-471-4045"
    assert find_account_number("Account Number 3501-6530-525 10/20/25") == "3501-6530-525"
    
    # Account numbers with spaces (very common format)
    assert find_account_number("Account Number: 5190 471 4045 not good") == "5190 471 4045"
    assert find_account_number("Account #: 1111 2222 3333 XX/XX/XX") == "1111 2222 3333"
    assert find_account_number("Account No: 9999 8888") == "9999 8888"
    
    # Account numbers with spaces around hyphens
    assert find_account_number("Account Number: 11111 - 123 ignore me") == "11111 - 123"
    assert find_account_number("Account No: 9999 - 8888 12/25/26") == "9999 - 8888"
    
    # Multiline format (keyword on one line, value on next)
    multiline_text = """
        Some text
        Account Number:
        123456789
        More text
    """
    assert find_account_number(multiline_text) == "123456789"
    
    # Multiline with spaces
    multiline_spaces = """
        Header
        Account #:
        5190 471 4045
        Footer
    """
    assert find_account_number(multiline_spaces) == "5190 471 4045"
    
    # Account num variant (same line)
    assert find_account_number("Account Num: 5555-6666") == "5555-6666"
    
    # Account num multiline
    multiline_account_num = """
        Header text
        Account Num
        1234 5678 9012 123.00
        Footer text
    """
    assert find_account_number(multiline_account_num) == "1234 5678 9012"
    
    # Another multiline variant with Account Num:
    multiline_num_colon = """
        Text before
        Account Num:
        111-222-333 should ignore
        Text after
    """
    assert find_account_number(multiline_num_colon) == "111-222-333"
    
    # No match cases
    assert find_account_number("No account info") is None


def test_determine_bill_split_first_page():
    """First page should never split"""
    split_info, amount, account = determine_bill_split(
        "Account Number: 12345\nAmount Due: $100.00",
        start_page=1, curr_page=1,
        prev_account_number=None, prev_amount_due=None
    )
    assert split_info is None
    assert amount == "100.00"
    assert account == "12345"


def test_determine_bill_split_amount_changed():
    """Amount changed should trigger split"""
    split_info, amount, account = determine_bill_split(
        "Account Number: 12345\nAmount Due: $200.00",
        start_page=1, curr_page=3,
        prev_account_number="12345", prev_amount_due="100.00"
    )
    assert split_info is not None
    assert split_info == (1, 2)
    assert amount == "200.00"


def test_determine_bill_split_same_values():
    """Same values should not split"""
    split_info, amount, account = determine_bill_split(
        "Account Number: 12345\nAmount Due: $100.00",
        start_page=1, curr_page=3,
        prev_account_number="12345", prev_amount_due="100.00"
    )
    assert split_info is None


def test_determine_bill_split_account_changed():
    """Account changed (tie-breaker) should split"""
    split_info, amount, account = determine_bill_split(
        "Account Number: 67890\nAmount Due: $100.00",
        start_page=1, curr_page=3,
        prev_account_number="12345", prev_amount_due="100.00"
    )
    assert split_info is not None
    assert split_info == (1, 2)
