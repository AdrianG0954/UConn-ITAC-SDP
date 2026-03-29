"""
Unit tests for backend/core/helpers.py
Tests helper functions for bill parsing: amount, account number, page numbers, and dates.
Run with: pytest tests/backend/core/test_helpers.py -v
"""

from datetime import datetime

from backend.core.helpers import (
    find_amount_due,
    find_account_number,
    find_page_numbers,
    find_bill_date,
)


class TestFindAmountDue:
    """Tests for find_amount_due function"""
    
    def test_standard_format_with_dollar_sign(self):
        """Test standard amount formats with dollar signs"""
        assert find_amount_due("total amount due: $123.45") == "123.45"
        assert find_amount_due("amount due: $1,234.56") == "1234.56"
        assert find_amount_due("total amount due: $99.99") == "99.99"
    
    def test_format_without_dollar_sign(self):
        """Test amounts without dollar signs"""
        assert find_amount_due("balance due: 456.78") == "456.78"
        assert find_amount_due("total due: 250.00") == "250.00"
    
    def test_amounts_with_zero_cents(self):
        """Test amounts with .00 cents"""
        assert find_amount_due("amount due: $123.00") == "123.00"
        assert find_amount_due("total due: 250.00") == "250.00"
    
    def test_amounts_without_cents(self):
        """Test whole dollar amounts without decimal"""
        assert find_amount_due("amount due: $123") == "123"
        assert find_amount_due("amount due: 456") == "456"
        assert find_amount_due("total amount due: $1,000") == "1000"
    
    def test_different_spacing(self):
        """Test amounts with various spacing"""
        assert find_amount_due("amount due: $ 789.50") == "789.50"
    
    def test_no_match_returns_none(self):
        """Test that text without amounts returns None"""
        assert find_amount_due("no payment info here") is None


class TestFindAccountNumber:
    """Tests for find_account_number function"""
    
    def test_standard_digit_only_format(self):
        """Test standard account numbers (digits only)"""
        assert find_account_number("account number: 1234567890 should ignore") == "1234567890"
        assert find_account_number("account #: 9876543210 123.00") == "9876543210"
        assert find_account_number("account no: 1111222233 $1000") == "1111222233"
        assert find_account_number("account number: 5555666677 1,000") == "5555666677"
    
    def test_account_numbers_with_hyphens(self):
        """Test account numbers containing hyphens"""
        assert find_account_number("account number: 111111-1233 ignore me") == "111111-1233"
        assert find_account_number("account #: 1234-5678 $10") == "1234-5678"
        assert find_account_number("account number: 5190-471-4045") == "5190-471-4045"
        assert find_account_number("account number 3501-6530-525 10/20/25") == "3501-6530-525"
    
    def test_account_numbers_with_spaces(self):
        """Test account numbers with spaces (common format)"""
        assert find_account_number("account number: 5190 471 4045 not good") == "5190 471 4045"
        assert find_account_number("account #: 1111 2222 3333 XX/XX/XX") == "1111 2222 3333"
        assert find_account_number("account no: 9999 8888") == "9999 8888"
    
    def test_account_numbers_with_spaces_and_hyphens(self):
        """Test account numbers with both spaces and hyphens"""
        assert find_account_number("account number: 11111 - 123 ignore me") == "11111 - 123"
        assert find_account_number("account no: 9999 - 8888 12/25/26") == "9999 - 8888"
    
    def test_multiline_format_basic(self):
        """Test account numbers on the line after keyword"""
        multiline_text = """
        some text
        account number:
        123456789
        more text
        """
        assert find_account_number(multiline_text) == "123456789"
    
    def test_multiline_format_with_spaces(self):
        """Test multiline account numbers with spaces"""
        multiline_spaces = """
        header
        account #:
        5190 471 4045
        footer
        """
        assert find_account_number(multiline_spaces) == "5190 471 4045"
    
    def test_account_num_variant(self):
        """Test 'account num' variant (same line)"""
        assert find_account_number("account num: 5555-6666") == "5555-6666"
    
    def test_account_num_multiline(self):
        """Test 'account num' multiline format"""
        multiline_account_num = """
        header text
        account num
        1234 5678 9012 123.00
        Footer text
        """
        assert find_account_number(multiline_account_num) == "1234 5678 9012"
    
    def test_account_num_with_colon_multiline(self):
        """Test 'account num:' with multiline format"""
        multiline_num_colon = """
        text before
        account num:
        111-222-333 should ignore
        text after
        """
        assert find_account_number(multiline_num_colon) == "111-222-333"
    
    def test_no_match_returns_none(self):
        """Test that text without account info returns None"""
        assert find_account_number("no account info") is None


class TestFindPageNumbers:
    """Tests for find_page_numbers function"""
    
    def test_standard_page_format(self):
        """Test standard 'page X of Y' format"""
        assert find_page_numbers("page 1 of 4") == (1, 4)
        assert find_page_numbers("page  2 of 3") == (2, 3)
        assert find_page_numbers("page 3  of  5 should ignore me") == (3, 5)
    
    def test_single_page_document(self):
        """Test single page documents"""
        assert find_page_numbers("page 1 of 1 1,000") == (1, 1)
    
    def test_no_match_returns_none(self):
        """Test that text without page info returns None"""
        assert find_page_numbers("no page info here") is None


class TestFindBillDate:
    """Tests for find_bill_date function"""
    
    def test_statement_date_keyword(self):
        """Test 'statement date' keyword"""
        result = find_bill_date("statement date: 01/15/2023 ignore me")
        assert result == datetime.date(datetime(2023, 1, 15, 0, 0))
    
    def test_billing_date_keyword(self):
        """Test 'billing date' keyword"""
        result = find_bill_date("billing date:  12-31-2022 ")
        assert result == datetime.date(datetime(2022, 12, 31, 0, 0))
    
    def test_invoice_date_keyword(self):
        """Test 'invoice date' keyword"""
        result = find_bill_date("invoice date: 3/5/21 $100.20")
        assert result == datetime.date(datetime(2021, 3, 5, 0, 0))
    
    def test_bill_date_keyword(self):
        """Test 'bill date' keyword"""
        result = find_bill_date("bill date 07-04-2020 ")
        assert result == datetime.date(datetime(2020, 7, 4, 0, 0))
    
    def test_date_of_statement_keyword(self):
        """Test 'date of statement' keyword"""
        result = find_bill_date("date of statement  01-15-2023")
        assert result == datetime.date(datetime(2023, 1, 15, 0, 0))
    
    def test_date_of_invoice_keyword(self):
        """Test 'date of invoice' keyword"""
        result = find_bill_date("date of invoice: 12/31/2022")
        assert result == datetime.date(datetime(2022, 12, 31, 0, 0))

    def test_no_match_returns_none(self):
        """Test that text without dates returns None"""
        assert find_bill_date("no date here") is None
        assert find_bill_date("date of statement: 13/31/2022") is None
