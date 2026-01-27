"""
Unit tests for backend/core/filtering.py
Tests filtering and date conversion functions for billing data.
Run with: pytest tests/backend/core/test_filtering.py -v
"""

import os
import sys
import pytest
from datetime import datetime, date

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

from backend.core.filtering import (
    convert_to_date_objects,
    filter_by_last_12_months,
    convert_back_to_str
)
from backend.endpoints.schemas import ParsedBillData

@pytest.fixture
def sample_data1():
    """Provides unsorted sample billing period data with 1 bill per month"""
    data1= [
        {'billing_period_start_date': '04/03/2024', 'billing_period_end_date': '05/03/2024'},
        {'billing_period_start_date': '01/03/2025', 'billing_period_end_date': '02/03/2025'},
        {'billing_period_start_date': '09/03/2024', 'billing_period_end_date': '10/03/2024'},
        {'billing_period_start_date': '03/03/2024', 'billing_period_end_date': '04/03/2024'},
        {'billing_period_start_date': '02/03/2025', 'billing_period_end_date': '03/03/2025'},
        {'billing_period_start_date': '11/03/2024', 'billing_period_end_date': '12/03/2024'},
        {'billing_period_start_date': '10/03/2024', 'billing_period_end_date': '11/03/2024'},
        {'billing_period_start_date': '03/03/2025', 'billing_period_end_date': '04/03/2025'},
        {'billing_period_start_date': '02/03/2024', 'billing_period_end_date': '03/03/2024'},
        {'billing_period_start_date': '06/03/2024', 'billing_period_end_date': '07/03/2024'},
        {'billing_period_start_date': '12/03/2024', 'billing_period_end_date': '01/03/2025'},
        {'billing_period_start_date': '01/03/2024', 'billing_period_end_date': '02/03/2024'},
        {'billing_period_start_date': '07/03/2024', 'billing_period_end_date': '08/03/2024'},
        {'billing_period_start_date': '08/03/2024', 'billing_period_end_date': '09/03/2024'},
        {'billing_period_start_date': '05/03/2024', 'billing_period_end_date': '06/03/2024'}
    ]
   
    parsedData1 = []
    for data in data1:
        parsedData1.append({"bill_data": ParsedBillData(error=False,bill_type="water",retryable=False,parsed_bill=data),
                            "parsed_bill": data,
                            "file_name": f"water{0}.pdf",
                            "bill_id": f"Bill_{0}"})

    return parsedData1


@pytest.fixture
def sample_data2():
    """Provides unsorted sample billing period data with some bills split into 2 per month"""
    data2= [
        {'billing_period_start_date': '04/03/2024', 'billing_period_end_date': '05/03/2024'},
        {'billing_period_start_date': '01/15/2025', 'billing_period_end_date': '01/31/2025'}, 
        {'billing_period_start_date': '09/03/2024', 'billing_period_end_date': '10/03/2024'},
        {'billing_period_start_date': '02/05/2025', 'billing_period_end_date': '03/02/2025'},  
        {'billing_period_start_date': '11/03/2024', 'billing_period_end_date': '12/03/2024'},
        {'billing_period_start_date': '10/03/2024', 'billing_period_end_date': '10/15/2024'},
        {'billing_period_start_date': '03/15/2024', 'billing_period_end_date': '04/02/2024'}, 
        {'billing_period_start_date': '02/03/2024', 'billing_period_end_date': '03/03/2024'},
        {'billing_period_start_date': '10/15/2024', 'billing_period_end_date': '11/03/2024'},
        {'billing_period_start_date': '06/03/2024', 'billing_period_end_date': '07/03/2024'},
        {'billing_period_start_date': '12/05/2024', 'billing_period_end_date': '01/03/2025'},  
        {'billing_period_start_date': '01/03/2024', 'billing_period_end_date': '01/31/2024'}, 
        {'billing_period_start_date': '03/03/2024', 'billing_period_end_date': '03/15/2024'}, 
        {'billing_period_start_date': '07/03/2024', 'billing_period_end_date': '08/03/2024'},
        {'billing_period_start_date': '08/03/2024', 'billing_period_end_date': '09/03/2024'},
        {'billing_period_start_date': '05/03/2024', 'billing_period_end_date': '06/03/2024'}
    ]

    parsedData2 = []
    for data in data2:
        parsedData2.append({"bill_data": ParsedBillData(error=False,bill_type="gas",retryable=False,parsed_bill=data),
                            "parsed_bill": data,
                            "file_name": f"gas{0}.pdf",
                            "bill_id": f"Bill_{0}"})

    return parsedData2


@pytest.fixture
def all_sample_data(sample_data1, sample_data2):
    """Provides list of all data"""
    return [sample_data1, sample_data2]


class TestConvertToDateObjects:
    """Tests for convert_to_date_objects function"""
    
    def test_converts_all_dates_to_date_objects(self, all_sample_data):
        """Test that billing period dates get correctly converted to Date objects"""
        for sample in all_sample_data:
            for item in sample:
                parsed_bill = item['parsed_bill']
                convert_to_date_objects(parsed_bill)
                assert isinstance(parsed_bill["billing_period_start_date"], date)
                assert isinstance(parsed_bill["billing_period_end_date"], date)


class TestSorting:
    """Tests for sorting functionality"""
    
    def test_sort_orders_by_start_date(self, all_sample_data):
        """Test that sorting by billing_period_start_date is correct"""
        for sample in all_sample_data:
            for item in sample:
                parsed_bill = item['parsed_bill']
                convert_to_date_objects(parsed_bill)
            sample.sort(key=lambda x: (x['parsed_bill']['billing_period_start_date'],
                                       x['parsed_bill']["billing_period_end_date"]))
            sorted_dates_sample_data = [item['parsed_bill']['billing_period_start_date'] for item in sample]
            assert sorted_dates_sample_data == sorted(sorted_dates_sample_data)


class TestConvertBackToStr:
    """Tests for convert_back_to_str function"""
    
    def test_converts_dates_back_to_strings(self, all_sample_data):
        """Test that billing period dates get turned back into strings"""
        for sample in all_sample_data:
            for item in sample:
                parsed_bill = item['parsed_bill']
                convert_to_date_objects(parsed_bill)
                convert_back_to_str(parsed_bill)
                assert isinstance(parsed_bill["billing_period_start_date"], str)
                assert isinstance(parsed_bill["billing_period_end_date"], str)

                # Confirm format (will throw error if not)
                datetime.strptime(parsed_bill["billing_period_start_date"], "%m/%d/%Y")
                datetime.strptime(parsed_bill["billing_period_end_date"], "%m/%d/%Y")


class TestFilterByLast12Months:
    """Tests for filter_by_last_12_months function"""
    
    def test_filtering_with_1pdf_per_month(self, sample_data1):
        """Test filtering where input contains 1 pdf per month"""
        for data in sample_data1:
            parsed_bill = data['parsed_bill']
            convert_to_date_objects(parsed_bill) 
        sample_data1.sort(key=lambda x: (x['parsed_bill']['billing_period_start_date'],
                                         x['parsed_bill']['billing_period_end_date']))
        filter_by_last_12_months(sample_data1)
        for data in sample_data1:
            parsed_bill = data['parsed_bill']
            convert_back_to_str(parsed_bill)

        truth = [
            {'billing_period_start_date': '01/03/2024', 'billing_period_end_date': '02/03/2024'},
            {'billing_period_start_date': '02/03/2024', 'billing_period_end_date': '03/03/2024'},
            {'billing_period_start_date': '03/03/2024', 'billing_period_end_date': '04/03/2024'},
            {'billing_period_start_date': '04/03/2024', 'billing_period_end_date': '05/03/2024'},
            {'billing_period_start_date': '05/03/2024', 'billing_period_end_date': '06/03/2024'},
            {'billing_period_start_date': '06/03/2024', 'billing_period_end_date': '07/03/2024'},
            {'billing_period_start_date': '07/03/2024', 'billing_period_end_date': '08/03/2024'},
            {'billing_period_start_date': '08/03/2024', 'billing_period_end_date': '09/03/2024'},
            {'billing_period_start_date': '09/03/2024', 'billing_period_end_date': '10/03/2024'},
            {'billing_period_start_date': '10/03/2024', 'billing_period_end_date': '11/03/2024'},
            {'billing_period_start_date': '11/03/2024', 'billing_period_end_date': '12/03/2024'},
            {'billing_period_start_date': '12/03/2024', 'billing_period_end_date': '01/03/2025'}
        ]

        truthParsed = []
        for data in truth:
            truthParsed.append({"bill_data": ParsedBillData(error=False,bill_type="water",retryable=False,parsed_bill=data),
                                "parsed_bill": data,
                                "file_name": f"water{0}.pdf",
                               "bill_id": f"Bill_{0}"})
    
        assert sample_data1 == truthParsed
    
    def test_filtering_with_many_pdf_per_month(self, sample_data2):
        """Test filtering where input can contain multiple pdfs per month"""
        for data in sample_data2:
            parsed_bill = data['parsed_bill']
            convert_to_date_objects(parsed_bill) 
        sample_data2.sort(key=lambda x: (x['parsed_bill']['billing_period_start_date'],
                                         x['parsed_bill']['billing_period_end_date']))
        filter_by_last_12_months(sample_data2)
        for data in sample_data2:
            parsed_bill = data['parsed_bill']
            convert_back_to_str(parsed_bill)

        truth = [
            {'billing_period_start_date': '01/03/2024', 'billing_period_end_date': '01/31/2024'},
            {'billing_period_start_date': '02/03/2024', 'billing_period_end_date': '03/03/2024'},
            {'billing_period_start_date': '03/03/2024', 'billing_period_end_date': '03/15/2024'},
            {'billing_period_start_date': '03/15/2024', 'billing_period_end_date': '04/02/2024'},
            {'billing_period_start_date': '04/03/2024', 'billing_period_end_date': '05/03/2024'},
            {'billing_period_start_date': '05/03/2024', 'billing_period_end_date': '06/03/2024'},
            {'billing_period_start_date': '06/03/2024', 'billing_period_end_date': '07/03/2024'},
            {'billing_period_start_date': '07/03/2024', 'billing_period_end_date': '08/03/2024'},
            {'billing_period_start_date': '08/03/2024', 'billing_period_end_date': '09/03/2024'},
            {'billing_period_start_date': '09/03/2024', 'billing_period_end_date': '10/03/2024'},
            {'billing_period_start_date': '10/03/2024', 'billing_period_end_date': '10/15/2024'},
            {'billing_period_start_date': '10/15/2024', 'billing_period_end_date': '11/03/2024'},
            {'billing_period_start_date': '11/03/2024', 'billing_period_end_date': '12/03/2024'},
            {'billing_period_start_date': '12/05/2024', 'billing_period_end_date': '01/03/2025'}
        ]

        truthParsed = []
        for data in truth:
            truthParsed.append({"bill_data": ParsedBillData(error=False,bill_type="gas",retryable=False,parsed_bill=data),
                                "parsed_bill": data,
                                "file_name": f"gas{0}.pdf",
                               "bill_id": f"Bill_{0}"})
    
        assert sample_data2 == truthParsed
    