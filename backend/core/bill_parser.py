from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO

import numpy as np
from typing import Optional
from typing import Dict, Any
import re

import pymupdf
from PIL import Image

from backend.utils.helpers import determine_bill_type
from backend.models.prompts import MODEL
from backend.core.config import get_openai_client, get_ocr_client

def resize_image_if_needed(image: Image.Image, max_dimension: int = 1500) -> Image.Image:
    """
    Resize image if either dimension exceeds max_dimension while maintaining aspect ratio.
    Not resizing can cause additional latency for the OCR process.
    
    Args:
        image: PIL Image object
        max_dimension: Maximum width or height in pixels
    
    Returns:
        Resized PIL Image object (or original if no resize needed)
    """
    width, height = image.size
    if width > max_dimension or height > max_dimension:
        ratio = max_dimension / max(width, height)
        new_size = (int(width * ratio), int(height * ratio))
        return image.resize(new_size, Image.Resampling.LANCZOS)
    return image

def find_amount_due(page_text: str) -> Optional[str]:
    """
    Uses regex to find the amount due on the current page of the pdf.
    This amount due is used to help identify bill boundaries.
    If not found, returns None.

    Args:
        page_text: text content of the pdf page

    Returns:
        extracted amount due or None if not found

    TODO:
        - are the keywords enough?
        - are the patterns enough?
    """
    keywords = [
        'total amount due', 'amount due', 'total due', 
        'balance due', 'amount owing'
    ]

    dollar_patterns = [
                r'\$\s*([\d,]+\.?\d*)',      # $123.45
                r'([\d,]+\.\d{2})',          # 123.45 (with cents)  
                r'([\d,]+)\.00',             # 123.00
                r'([\d,]+)(?=\s|$|\n)',      # 123 (standalone number)
            ]
    
    text_lower = page_text.lower()
    for keyword in keywords:
        keyword_pos = text_lower.find(keyword)
        if keyword_pos != -1:            
            text_after_keyword = page_text[keyword_pos:]
            
            for pattern in dollar_patterns:
                match = re.search(pattern, text_after_keyword)

                # if a match is found, clean to a standard format
                if match:
                    amount = match.group(1)
                    cleaned = amount.replace(',', '')
                    if '.' not in cleaned and cleaned.isdigit():
                        cleaned += '.00'
                    
                    return cleaned
    
    return None

def determine_bill_type_new(page_text: str) -> Optional[str]:
    """
    Uses regex or keyword matching to determine the bill type on the current page of the pdf.
    If not found, returns None.

    Args:
        page_text: text content of the pdf page

    Returns:
        extracted bill type or None if not found

    """
    pass


def find_account_number(page_text: str) -> Optional[str]:
    """
    Uses regex to find the account number on the current page of the pdf.
    If not found, returns None.

    Args:
        page_text: text content of the pdf page

    Returns:
        extracted account number or None if not found

    TODO: 
        - are the keywords enough?
    """

    # Keywords to find account number 
    keywords = ['account number', 'account #', 'account no', 'account num']
    lines = page_text.split('\n')
    
    # Common pattern: captures account numbers (digits with spaces/hyphens)
    # Stops when it detects non-account-number data:
    # - Dates: digits followed by / (e.g., "12/12/13")
    # - Amounts: digits followed by $, ., or , (e.g., "$123", "123.00", "1,234")
    # - Text: any non-digit/space/hyphen character (e.g., "(123)", "#456", etc.)
    # Limitation: "23321-32323 23" is ambiguous (could be part of account or trailing data)
    account_num_pattern = r'(\d+(?:[\s-]+\d+)*?)(?=\s+(?:\d+[/.$,]|[^\d\s-])|\s*$)'
    
    for keyword in keywords:
        for i, line in enumerate(lines):
            line_lower = line.lower().strip()            
     
            if keyword in line_lower:
                # Try to find account number on same line
                same_line_match = re.search(rf'{re.escape(keyword)}\s*:?\s*{account_num_pattern}', line, re.IGNORECASE)
                if same_line_match:
                    return same_line_match.group(1).strip()
                
                # If not found on same line, check next line (multiline format)
                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    next_line_match = re.search(rf'^{account_num_pattern}', next_line)
                    if next_line_match:
                        return next_line_match.group(1).strip()

    return None

def determine_bill_split(page_text: str, start_page: int, curr_page: int, prev_account_number: Optional[str], prev_amount_due: Optional[str]) -> tuple[Optional[tuple], Optional[str], Optional[str]]:
    """
    Returns a tuple indicating the start and end page of the bill.
    None is returned if no bill boundary is detected.

    Args:
        page_text: text content of the pdf page
        start_page: starting page number of the current bill being processed

    Returns:
        tuple of (start_page, end_page) if bill boundary detected, else None
    
    TODO:
        - maybe we dont need curr_page as page.number could be none?
    """
    amount_due = find_amount_due(page_text)
    account_number = find_account_number(page_text)

    if (prev_account_number is None and prev_amount_due is None):
        return None, amount_due, account_number

    if amount_due and prev_amount_due and prev_amount_due != amount_due:
        return (start_page, curr_page - 1), amount_due, account_number

    # in the event amount dues are the same, use account number as a tie breaker.
    if account_number and prev_account_number and prev_account_number != account_number:
        return (start_page, curr_page - 1), amount_due, account_number

    return None, amount_due, account_number

def multithread(jobs):
    """
    using multithreading, this code sends multiple requests to OpenAPI
    to parse bills concurrently.

    input: jobs to process (subject to change based on implementation) 

    Args:
        jobs: dict of bill types to list of pdf names (subject to change)
    
    Returns:
        parsed bills as dict of bill types to dict of pdf names to parsed data (subject to change)
    
    TODO:
        - implement error handling for failed requests
    """
    parsedBills = defaultdict(dict)
    with ThreadPoolExecutor(max_workers=10) as ex:
         # list of requests
        futures = []
        
        # map future to metadata output
        future_to_metadata = {} 

        for billType, billList in jobs.items():
            for pdfName in billList:
                # simulate cache fetch
                pdfPath = pdfName # TODO: replace with path to pdf locally
                text = process_pdf(pdfPath)
                bill_schema, template = determine_bill_type(billType)
                future = ex.submit(parse_bill, text, bill_schema, template)
                future_to_metadata[future] = (billType, pdfName)
                futures.append(future)

        for f in as_completed(futures):
            if f.exception():
                # ERROR PROCESSING WOULD BE HERE
                # POSSIBLE PROPAGATION TO THE USER/LOGGING
                print(f"Error processing bill: {f.exception()}")
                continue

            try:
                parsedBill, totalTime, inputTokens, outputTokens = f.result()
                billType, pdfName = future_to_metadata[f]
                parsedBills[billType][pdfName] = (parsedBill, totalTime, inputTokens, outputTokens)
            except Exception as e:
                # ERROR PROCESSING WOULD BE HERE
                # POSSIBLE PROPAGATION TO THE USER/LOGGING
                print(f"Error processing bill: {e}")
                continue

    return parsedBills

def parse_bill(text, bill_schema, template):
    """
    Sends request to OpenAI to parse bill depending on Bill type.

    Args:
        text: extracted text from bill
        bill_schema: BaseModel schema for bill type
        template: prompt template for bill type

    Returns:
        parsed bill data as per schema

    TODO: 
        - error handling for OpenAI request failures
    """
    result = get_openai_client().responses.parse(
        model=MODEL,
        input=[
            {"role": "system", "content": template},
            {"role": "user", "content": text},
        ],
        text_format=bill_schema
    )
    
    # return (
    #     result.output_parsed,
    #     total_time,
    #     result.usage.input_tokens,
    #     result.usage.output_tokens,
    # )
    return result.output_parsed
    

def process_pdf(pdfPath) -> Dict[str, Dict[str, Any]]:
    """
    takes in the path to the user uploaded pdf, and extracts text using
    a seperate function.

    Args:
        pdfPath: path to pdf file

    Returns:
        A dict mapping bills to their page split, text, and type. (to return to user)

    TODO:
        - is this function necessary? (it might be better to just call extract_pdf_text directly)
        - error handling for file not found, invalid pdf, etc.
    """
    doc = pymupdf.open(pdfPath)
    return extract_pdf_text(doc=doc, dpi=300, max_dimensions=1500)


def extract_pdf_text(doc: pymupdf.Document, dpi: int = 300, max_dimensions: int = 1500) -> Dict[str, Dict[str, Any]]:
    """
    Extract text from PDF by trying embedded text first, then falling back to OCR.
    
    Args:
        doc: PyMuPDF Document object
        dpi: DPI for rendering pages (higher = better quality)
    
    Returns:
        A dict mapping bills to their page split, text, and type.

    TODO:
        - how should we include pdf name in the dict?
        - determine bill type code...
    """
    bill_splits = {}
    bill_text = ""
    start_page, curr_page = 0, 0
    prev_amount_due, prev_account_number = None, None
    
    for page in doc:
        embedded_text = page.get_text(sort=True).strip() # type: ignore
        page_text = ""
        ocr_result = []
        
        if embedded_text:
            page_text += embedded_text + "\n"
            images = page.get_images(full=True)

            for img_info in images:
                xref = img_info[0]  # the XREF of the image
                base_image = doc.extract_image(xref)  # extract the image
                image_bytes = base_image["image"]     # the actual bytes
                
                image = Image.open(BytesIO(image_bytes)).convert("RGB")
                image = resize_image_if_needed(image, max_dimensions)

                # Perform OCR on the image
                img_array = np.array(image)
                res = get_ocr_client().predict(img_array)[0]['rec_texts']
                ocr_result.extend(res)
        else:
            # Render page as image and use OCR
            pix = page.get_pixmap(dpi=dpi) # type: ignore
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            image = resize_image_if_needed(image, max_dimensions)
                
            # Perform OCR on the image
            img_array = np.array(image)
            ocr_result = get_ocr_client().predict(img_array)[0]['rec_texts']     

        page_text += " ".join(ocr_result) + "\n"

        split_info, curr_amount_due, curr_account_number = determine_bill_split(page_text, start_page, curr_page,
                                          prev_account_number,
                                          prev_amount_due)
        
        print(f"Page {curr_page}: Amount Due: {curr_amount_due}, Account Number: {curr_account_number}")

        if split_info:
            page_start, page_end = split_info
            
            # determine bill type here (To be updated)
            # bill_type = determine_bill_type(bill_text)

            print(f"Detected bill split: Pages {page_start + 1} to {page_end + 1}")
            bill_splits[f"Bill_{len(bill_splits)}"] = {
                    "split": (page_start, page_end),
                    "text": bill_text,
                    "type": "bill_type (to be updated)"
                }
            start_page = curr_page
            bill_text = page_text
        else:
            bill_text += page_text 

        if curr_amount_due is not None:
            prev_amount_due = curr_amount_due
        if curr_account_number is not None:
            prev_account_number = curr_account_number

        curr_page += 1

    # capturing last bill 
    if bill_text.strip():
        # bill_type = determine_bill_type(bill_text)
        bill_splits[f"Bill_{len(bill_splits)}"] = {
                "split": (start_page, curr_page - 1),
                "text": bill_text,
                "type": "bill_type (to be updated)"
            }

    return bill_splits

# if __name__ == "__main__":
#     # Example usage
#     pdf_path = "/Users/adriangarcia/Desktop/cse_uconn/senior_design_project/SDP_13/sample_bills/elec_bill.pdf"  # Replace with actual PDF path
#     doc = pymupdf.open(pdf_path)
#     bills = extract_pdf_text(doc)
