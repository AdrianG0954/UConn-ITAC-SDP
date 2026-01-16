"""
Unit tests for backend/core/bill_parser.py
Tests the determine_bill_split function for bill boundary detection.
Run with: pytest tests/backend/core/test_bill_parser.py -v
"""

import os
import sys
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

from backend.core.bill_parser import determine_bill_split


class TestDetermineBillSplit:
    """Tests for determine_bill_split function"""
    
    def test_first_page_never_splits(self):
        """Test that first page never triggers a split"""
        split_info, amount, account, page_numbers, statement_date = determine_bill_split(
            "account number: 12345\namount due: $100.00",
            start_page=1, curr_page=1,
            prev_account_number=None, prev_amount_due=None,
            prev_page_numbers=None, prev_statement_date=None
        )
        assert split_info is None
        assert amount == "100.00"
        assert account == "12345"
    
    def test_split_when_amount_changes(self):
        """Test that amount change alone does NOT trigger split (weak signal, score=3 < threshold=5)"""
        split_info, amount, account, page_numbers, statement_date = determine_bill_split(
            "account number: 12345\namount due: $200.00",
            start_page=1, curr_page=3,
            prev_account_number="12345", prev_amount_due="100.00",
            prev_page_numbers=None, prev_statement_date=None
        )
        assert split_info is None  # Amount change alone is too weak
        assert amount == "200.00"
    
    def test_split_when_amount_and_date_change(self):
        """Test split when both amount and date change (3+3=6 points >= threshold)"""
        split_info, amount, account, page_numbers, statement_date = determine_bill_split(
            "account number: 12345\namount due: $200.00\nstatement date: 02/15/2023",
            start_page=1, curr_page=3,
            prev_account_number="12345", prev_amount_due="100.00",
            prev_page_numbers=None, prev_statement_date=datetime(2023, 1, 15)
        )
        assert split_info is not None
        assert split_info == (1, 2)
        assert amount == "200.00"
    
    def test_no_split_when_values_same(self):
        """Test no split when all values remain the same"""
        split_info, amount, account, page_numbers, statement_date = determine_bill_split(
            "account number: 12345\namount due: $100.00",
            start_page=1, curr_page=3,
            prev_account_number="12345", prev_amount_due="100.00",
            prev_page_numbers=None, prev_statement_date=None
        )
        assert split_info is None
    
    def test_split_when_account_changes(self):
        """Test split detection when account number changes"""
        split_info, amount, account, page_numbers, statement_date = determine_bill_split(
            "account number: 67890\namount due: $100.00",
            start_page=1, curr_page=3,
            prev_account_number="12345", prev_amount_due="100.00",
            prev_page_numbers=None, prev_statement_date=None
        )
        assert split_info is not None
        assert split_info == (1, 2)
    
    def test_split_when_page_numbers_reset(self):
        """Test split detection when page numbers reset to 1"""
        split_info, amount, account, page_numbers, statement_date = determine_bill_split(
            "account number: 12345\namount due: $100.00\npage 1 of 3",
            start_page=1, curr_page=3,
            prev_account_number="12345", prev_amount_due="100.00",
            prev_page_numbers=(1, 1), prev_statement_date=None
        )
        assert split_info is not None
        assert split_info == (1, 2)
    
    def test_split_when_statement_date_changes(self):
        """Test split detection when statement date changes"""
        split_info, amount, account, page_numbers, statement_date = determine_bill_split(
            "account number: 12345\namount due: $100.00\nstatement date: 01/15/2023",
            start_page=1, curr_page=3,
            prev_account_number="123456", prev_amount_due="100.00",
            prev_page_numbers=None, prev_statement_date=datetime(2022, 12, 31)
        )
        assert split_info is not None
        assert split_info == (1, 2)
