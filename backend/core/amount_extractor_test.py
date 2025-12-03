import re
from typing import Optional
import pymupdf

def find_account_number(page_text: str) -> Optional[str]:
    """
    Finds the account number on the pdf and extracts it.
    If not present, returns None.
    """

    # Keywords to find account number
    keywords = ['account number', 'account #', 'account no']
    lines = page_text.split('\n')
    
    for keyword in keywords:
        for line in lines:
            line_lower = line.lower().strip()            
     
            # Check if line contains keyword followed by colon
            if keyword in line_lower:
                same_line_match = re.search(rf'{re.escape(keyword)}\s*:\s*(\d+(?:\s*[-\s]+\s*\d+)*)', line, re.IGNORECASE)
                if same_line_match:
                    return same_line_match.group(1).strip()

    return None

def find_amount_due(page_text: str) -> Optional[str]:
    """
    Finds the amount due on the pdf and extracts it.
    If not present, returns None.
    """
    keywords = [
        'total amount due', 'amount due', 'total due', 
        'balance due', 'amount owing'
    ]
    
    text_lower = page_text.lower()
    
    for keyword in keywords:
        keyword_pos = text_lower.find(keyword)
        if keyword_pos != -1:            
            # look at the rest of the text
            text_after_keyword = page_text[keyword_pos:]
            
            # Find any dollar amount pattern after the keyword
            dollar_patterns = [
                r'\$\s*([\d,]+\.?\d*)',      # $123.45
                r'([\d,]+\.\d{2})',          # 123.45 (with cents)  
                r'([\d,]+)\.00',             # 123.00
                r'([\d,]+)(?=\s|$|\n)',      # 123 (standalone number)
            ]
            
            for pattern in dollar_patterns:
                match = re.search(pattern, text_after_keyword)
                if match:
                    amount = match.group(1)
                    cleaned = amount.replace(',', '')
                    if '.' not in cleaned and cleaned.isdigit():
                        cleaned += '.00'
                    
                    return cleaned
    
    return None

def pdf_splitter(pdf: pymupdf.Document):
    """
    input: pdf to process

    output: 
    - list of (start_page, end_page) for each bill
    - bill types
    """

    # walk each page
    prev_amount_due = None
    prev_account_number = None
    start_page = 1
    bill_splits = {} # dict containing bill type and projected split
    current_blob = ""
    for page_num in range(len(pdf)):
        page = pdf.load_page(page_num)
        text = page.get_text(sort=True).strip() # type: ignore
        # TODO: handle OCR here

        # extract amount due and account number
        amount_due = find_amount_due(text)
        account_number = find_account_number(text)

        # determine if new bill starts
        if ((prev_account_number is not None and prev_amount_due is not None) and
            (amount_due is not None or account_number is not None)):

            if (amount_due and prev_amount_due != amount_due) or \
               (account_number and prev_account_number != account_number):

                bill_splits[f"Bill_{len(bill_splits) + 1}"] = {
                    "split": (start_page, page_num + 1),
                    "type": "bill_type_placeholder"
                }
                start_page = page_num + 1
                current_blob = text
        else:
            # continuation of current bill
            current_blob += text + "\n" 

        prev_amount_due = amount_due if amount_due is not None else prev_amount_due
        prev_account_number = account_number if account_number is not None else prev_account_number

    # handle last bill
    bill_splits[f"Bill_{len(bill_splits) + 1}"] = {
        "split": (start_page, len(pdf)),
        "type": "bill_type_placeholder"
    }

    return bill_splits

if __name__ == "__main__":
    doc = pymupdf.open("/Users/adriangarcia/Desktop/cse_uconn/senior_design_project/SDP_13/sample_bills/CMP-JAN.pdf")
    bill_splits = pdf_splitter(doc)
    print(bill_splits)
