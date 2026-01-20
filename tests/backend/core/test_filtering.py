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
    load_jsons,
    convert_to_date_objects,
    filter_by_last_12_months,
    convert_back_to_str
)


@pytest.fixture
def sample_data1():
    """Provides unsorted sample billing period data with 1 bill per month"""
    return [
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


@pytest.fixture
def sample_data2():
    """Provides unsorted sample billing period data with some bills split into 2 per month"""
    return [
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


@pytest.fixture
def electric_data():
    """Provides unsorted actual Electric billing period data"""
    return load_jsons('Truth/Electric')


@pytest.fixture
def gas_data():
    """Provides unsorted actual Gas period data"""
    return load_jsons('Truth/Gas')


@pytest.fixture
def water_data():
    """Provides unsorted actual Water period data"""
    return load_jsons('Truth/Water')


@pytest.fixture
def all_sample_data(sample_data1, sample_data2, electric_data, gas_data, water_data):
    """Provides list of all data"""
    return [sample_data1, sample_data2, electric_data, gas_data, water_data]


class TestConvertToDateObjects:
    """Tests for convert_to_date_objects function"""
    
    def test_converts_all_dates_to_date_objects(self, all_sample_data):
        """Test that billing period dates get correctly converted to Date objects"""
        for sample in all_sample_data:
            convert_to_date_objects(sample)
            for item in sample:
                assert isinstance(item["billing_period_start_date"], date)
                assert isinstance(item["billing_period_end_date"], date)


class TestSorting:
    """Tests for sorting functionality"""
    
    def test_sort_orders_by_start_date(self, all_sample_data):
        """Test that sorting by billing_period_start_date is correct"""
        for sample in all_sample_data:
            convert_to_date_objects(sample)
            sample.sort(key=lambda x: x['billing_period_start_date'])
            sorted_dates_sample_data = [item["billing_period_start_date"] for item in sample]
            assert sorted_dates_sample_data == sorted(sorted_dates_sample_data)


class TestConvertBackToStr:
    """Tests for convert_back_to_str function"""
    
    def test_converts_dates_back_to_strings(self, all_sample_data):
        """Test that billing period dates get turned back into strings"""
        for sample in all_sample_data:
            convert_to_date_objects(sample)
            convert_back_to_str(sample)

            for item in sample:
                assert isinstance(item["billing_period_start_date"], str)
                assert isinstance(item["billing_period_end_date"], str)

                # Confirm format (will throw error if not)
                datetime.strptime(item["billing_period_start_date"], "%m/%d/%Y")
                datetime.strptime(item["billing_period_end_date"], "%m/%d/%Y")


class TestFilterByLast12Months:
    """Tests for filter_by_last_12_months function"""
    
    def test_filtering_with_1pdf_per_month(self, sample_data1):
        """Test filtering where input contains 1 pdf per month"""
        convert_to_date_objects(sample_data1) 
        sample_data1.sort(key=lambda x: (x['billing_period_start_date'],x['billing_period_end_date']))
        test = filter_by_last_12_months(sample_data1)
        convert_back_to_str(sample_data1) 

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
        assert test == truth 
    
    def test_filtering_with_many_pdf_per_month(self, sample_data2):
        """Test filtering where input can contain multiple pdfs per month"""
        convert_to_date_objects(sample_data2) 
        sample_data2.sort(key=lambda x: (x['billing_period_start_date'],x['billing_period_end_date']))

        test = filter_by_last_12_months(sample_data2)
        convert_back_to_str(sample_data2) 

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
        assert test == truth 
    
    def test_actual_electric_bills(self, electric_data):
        """Test filtering on Electric bills"""
        convert_to_date_objects(electric_data) 
        electric_data.sort(key=lambda x: (x['billing_period_start_date'],x['billing_period_end_date']))

        test = filter_by_last_12_months(electric_data)
        convert_back_to_str(electric_data) 

        # Get only billing_period_start_date and billing_period_end_date keys from json
        for i, json_file in enumerate(test):
            only_billing_period_keys = {}
            for key, value in json_file.items():
                if key == 'billing_period_start_date' or key == 'billing_period_end_date':
                    only_billing_period_keys[key] = value
                    test[i] = only_billing_period_keys
        
        # Note there are duplicates here because we picked random electric bills
        truth = [
            {'billing_period_start_date': '01/03/2024', 'billing_period_end_date': '02/01/2024'},
            {'billing_period_start_date': '03/04/2024', 'billing_period_end_date': '04/02/2024'},
            {'billing_period_start_date': '06/03/2024', 'billing_period_end_date': '07/03/2024'},
            {'billing_period_start_date': '06/03/2024', 'billing_period_end_date': '07/03/2024'},
            {'billing_period_start_date': '09/04/2024', 'billing_period_end_date': '10/02/2024'},
            {'billing_period_start_date': '09/04/2024', 'billing_period_end_date': '10/02/2024'},
            {'billing_period_start_date': '10/02/2024', 'billing_period_end_date': '10/31/2024'},
            {'billing_period_start_date': '10/02/2024', 'billing_period_end_date': '10/31/2024'},
            {'billing_period_start_date': '10/02/2024', 'billing_period_end_date': '10/31/2024'},
            {'billing_period_start_date': '10/02/2024', 'billing_period_end_date': '10/31/2024'},
            {'billing_period_start_date': '10/31/2024', 'billing_period_end_date': '12/03/2024'},
            {'billing_period_start_date': '10/31/2024', 'billing_period_end_date': '12/03/2024'},
            {'billing_period_start_date': '10/31/2024', 'billing_period_end_date': '12/03/2024'},
            {'billing_period_start_date': '10/31/2024', 'billing_period_end_date': '12/03/2024'},
            {'billing_period_start_date': '12/03/2024', 'billing_period_end_date': '01/03/2025'}
        ]
        assert test == truth 
    
    def test_actual_gas_bills(self, gas_data):
        """Test filtering on Gas bills"""
        convert_to_date_objects(gas_data) 
        gas_data.sort(key=lambda x: x['billing_period_start_date'])
        gas_data.sort(key=lambda x: (x['billing_period_start_date'],x['billing_period_end_date']))

        test = filter_by_last_12_months(gas_data)

        convert_back_to_str(gas_data) 

        # Get only billing_period_start_date and billing_period_end_date keys from json
        for i, json_file in enumerate(test):
            only_billing_period_keys = {}
            for key, value in json_file.items():
                if key == 'billing_period_start_date' or key == 'billing_period_end_date':
                    only_billing_period_keys[key] = value
                    test[i] = only_billing_period_keys
        
        # Note there are duplicates here because we picked random gas bills
        truth = [
            {'billing_period_start_date': '01/01/2024', 'billing_period_end_date': '01/31/2024'},
            {'billing_period_start_date': '02/29/2024', 'billing_period_end_date': '03/31/2024'},
            {'billing_period_start_date': '03/01/2024', 'billing_period_end_date': '03/31/2024'},
            {'billing_period_start_date': '03/01/2024', 'billing_period_end_date': '03/31/2024'},
            {'billing_period_start_date': '03/31/2024', 'billing_period_end_date': '04/30/2024'},
            {'billing_period_start_date': '04/01/2024', 'billing_period_end_date': '04/30/2024'},
            {'billing_period_start_date': '05/31/2024', 'billing_period_end_date': '06/30/2024'},
            {'billing_period_start_date': '09/30/2024', 'billing_period_end_date': '10/31/2024'},
            {'billing_period_start_date': '09/30/2024', 'billing_period_end_date': '10/31/2024'},
            {'billing_period_start_date': '10/31/2024', 'billing_period_end_date': '11/30/2024'},
            {'billing_period_start_date': '10/31/2024', 'billing_period_end_date': '11/30/2024'},
            {'billing_period_start_date': '11/01/2024', 'billing_period_end_date': '11/30/2024'},
            {'billing_period_start_date': '11/01/2024', 'billing_period_end_date': '11/30/2024'},
            {'billing_period_start_date': '12/01/2024', 'billing_period_end_date': '12/31/2024'},
            {'billing_period_start_date': '12/01/2024', 'billing_period_end_date': '12/31/2024'}
        ]
        assert test == truth 
    
    def test_actual_water_bills(self, water_data):
        """Test filtering on Water bills"""
        convert_to_date_objects(water_data) 
        water_data.sort(key=lambda x: x['billing_period_start_date'])
        water_data.sort(key=lambda x: (x['billing_period_start_date'],x['billing_period_end_date']))

        test = filter_by_last_12_months(water_data)
        convert_back_to_str(water_data) 

        # Get only billing_period_start_date and billing_period_end_date keys from json
        for i, json_file in enumerate(test):
            only_billing_period_keys = {}
            for key, value in json_file.items():
                if key == 'billing_period_start_date' or key == 'billing_period_end_date':
                    only_billing_period_keys[key] = value
                    test[i] = only_billing_period_keys
        
        # Note there are duplicates here and overlapping periods because we picked random water bills
        truth = [
            {'billing_period_start_date': '12/28/2023', 'billing_period_end_date': '03/28/2024'},
            {'billing_period_start_date': '01/12/2024', 'billing_period_end_date': '02/14/2024'},
            {'billing_period_start_date': '01/12/2024', 'billing_period_end_date': '02/14/2024'},
            {'billing_period_start_date': '02/14/2024', 'billing_period_end_date': '03/15/2024'},
            {'billing_period_start_date': '02/14/2024', 'billing_period_end_date': '03/15/2024'},
            {'billing_period_start_date': '03/15/2024', 'billing_period_end_date': '04/16/2024'},
            {'billing_period_start_date': '04/16/2024', 'billing_period_end_date': '05/20/2024'},
            {'billing_period_start_date': '05/20/2024', 'billing_period_end_date': '06/19/2024'},
            {'billing_period_start_date': '05/20/2024', 'billing_period_end_date': '06/19/2024'},
            {'billing_period_start_date': '06/19/2024', 'billing_period_end_date': '07/19/2024'},
            {'billing_period_start_date': '06/19/2024', 'billing_period_end_date': '07/23/2024'},
            {'billing_period_start_date': '07/23/2024', 'billing_period_end_date': '08/23/2024'},
            {'billing_period_start_date': '08/23/2024', 'billing_period_end_date': '09/18/2024'},
            {'billing_period_start_date': '09/28/2024', 'billing_period_end_date': '12/27/2024'},
            {'billing_period_start_date': '10/18/2024', 'billing_period_end_date': '11/21/2024'}
        ]
        assert test == truth 
