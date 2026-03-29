import datetime

import re
import dateutil.parser
from PIL import Image 
from typing import Optional

def find_amount_due(page_text: str) -> Optional[str]:
    keywords = [
        'total amount due', 'amount due', 'total due', 
        'balance due', 'amount owing', 'total owing', 
    ]
    lines = page_text.split('\n')
    table = str.maketrans('', '', '$,')

    """
    this captures amounts like:
    $123.45, 123.45, 123.00, 123, negatives, etc, until the next non-numeric character
    """
    dollar_pattern = r'\$?\s*-?\s*([\d,]+(?:\.\d+)?)'

    for keyword in keywords:
        for i, line in enumerate(lines):
            line = line.strip()
            match = None
            if keyword in line:
                same_line_match = re.search(rf'{re.escape(keyword)}\s*:?\s*({dollar_pattern})', line, re.IGNORECASE)
                if same_line_match:
                    match = same_line_match
                # check next line if line ends with keyword pattern
                elif i + 1 < len(lines) and re.search(rf'{re.escape(keyword)}\s*:?\s*$', line, re.IGNORECASE):
                    next_line = lines[i + 1].strip()
                    next_line_match = re.search(rf'^\s*{dollar_pattern}', next_line)
                    if next_line_match:
                        match = next_line_match
            if match:
                return match.group(1).translate(table).strip()

    return None

def find_account_number(page_text: str) -> Optional[str]:
    """
    Uses regex to find the account number on the current page of the pdf.
    If not found, returns None.

    TODO:
        - are the keywords enough?
    """
    keywords = ['account number', 'account #', 'account no', 'account num', 'acct #', 'acct no', 'acct num']
    lines = page_text.split('\n')
    
    # Stops when it detects non-account-number data:
    # - Dates: digits followed by / (e.g., "12/12/13")
    # - Amounts: digits followed by $, ., or , (e.g., "$123", "123.00", "1,234")
    # - Text: any non-digit/space/hyphen character (e.g., "(123)", "#456", etc.)
    account_num_pattern = r'(\d+(?:[\s-]+\d+)*?)(?=\s+(?:\d+[/.$,]|[^\d\s-])|\s*$)'
    
    for keyword in keywords:
        for i, line in enumerate(lines):
            line = line.strip()
            match = None
            if keyword in line:
                same_line_match = re.search(rf'{re.escape(keyword)}\s*:?\s*{account_num_pattern}', line, re.IGNORECASE)
                if same_line_match:
                    match = same_line_match
                # check next line if line ends with keyword pattern
                elif i + 1 < len(lines) and re.search(rf'{re.escape(keyword)}\s*:?\s*$', line, re.IGNORECASE):
                    next_line = lines[i + 1].strip()
                    next_line_match = re.search(rf'^\s*{account_num_pattern}', next_line)
                    if next_line_match:
                        match = next_line_match
            if match:
                return match.group(1).strip()

    return None

def find_page_numbers(page_text: str) -> Optional[tuple[int, int]]:
    # capture patterns like "Page 1 of 5"
    page_number_pattern = r'page\s+(\d+)\s+of\s+(\d+)'
    if match := re.search(page_number_pattern, page_text):
        return (int(match.group(1)), int(match.group(2)))
    
    return None

def find_bill_date(page_text: str) -> Optional[datetime.date]:
    keywords = [
        'statement date', 
        'billing date', 
        'invoice date', 
        'bill date', 
        'date of statement',
        'date of invoice',
    ]
    lines = page_text.split('\n')

    # capture patterns like "MM/DD/YYYY", or "MM-DD-YYYY"
    bill_date_pattern = r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})'

    def _parse_bill_date(candidate: str) -> Optional[datetime.date]:
        """
        Parse bill dates safely using month-first assumptions for numeric formats.
        Return None for invalid/partial matches.
        """
        try:
            return dateutil.parser.parse(candidate, dayfirst=False, yearfirst=False, fuzzy=False).date()
        except (ValueError, dateutil.parser.ParserError, OverflowError):
            return None

    for keyword in keywords:
        for i, line in enumerate(lines):
            line = line.strip()
            if keyword in line:
                pattern = rf'{re.escape(keyword)}\s*:?\s*{bill_date_pattern}'
                if match := re.search(pattern, line, re.IGNORECASE):
                    parsed = _parse_bill_date(match.group(1))
                    if parsed:
                        return parsed
                    
                # check next line if line ends with keyword pattern
                if i + 1 < len(lines) and re.search(rf'{re.escape(keyword)}\s*:?\s*$', line, re.IGNORECASE):
                    next_line = lines[i + 1].strip()
                    if match := re.search(rf'^\s*{bill_date_pattern}', next_line):
                        parsed = _parse_bill_date(match.group(1))
                        if parsed:
                            return parsed
    return None
