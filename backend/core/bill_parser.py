import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO

import numpy as np
import json
from collections import defaultdict
from typing import Optional, Dict
import re
from pymupdf import Document
from pathlib import Path
import pymupdf
from PIL import Image

from backend.utils.helpers import determine_bill_type
from backend.models.prompts import MODEL
from backend.core.config import get_openai_client, get_ocr_client, DIRECTORY
from backend.endpoints.schemas import ParseBillResponse, ParsedBillData

def resize_image_if_needed(image: Image.Image, max_dimensions: int = 1500) -> Image.Image:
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
    if width > max_dimensions or height > max_dimensions:
        ratio = max_dimensions / max(width, height)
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
    
    for keyword in keywords:
        keyword_pos = page_text.find(keyword)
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

def find_account_number(page_text: str) -> Optional[str]:
    """
    Uses regex to find the account number on the current page of the pdf.
    If not found, returns None.

    TODO:
        - are the keywords enough?
    """
    keywords = ['account number', 'account #', 'account no', 'account num']
    lines = page_text.split('\n')
    
    # Common pattern: captures account numbers (digits with spaces/hyphens)
    # Stops when it detects non-account-number data:
    # - Dates: digits followed by / (e.g., "12/12/13")
    # - Amounts: digits followed by $, ., or , (e.g., "$123", "123.00", "1,234")
    # - Text: any non-digit/space/hyphen character (e.g., "(123)", "#456", etc.)
    account_num_pattern = r'(\d+(?:[\s-]+\d+)*?)(?=\s+(?:\d+[/.$,]|[^\d\s-])|\s*$)'
    
    for keyword in keywords:
        for i, line in enumerate(lines):
            line = line.strip()

            if keyword in line:
                same_line_match = re.search(rf'{re.escape(keyword)}\s*:?\s*{account_num_pattern}', line, re.IGNORECASE)
                if same_line_match:
                    return same_line_match.group(1).strip()
                
                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    next_line_match = re.search(rf'^{account_num_pattern}', next_line)
                    if next_line_match:
                        return next_line_match.group(1).strip()
    return None

"""
    Extract page numbering like "Page 2 of 5".
    Returns (current_page, total_pages) or None.
"""
def find_page_numbers(page_text: str) -> Optional[tuple[int, int]]:
    if match := re.search(r'page\s+(\d+)\s+of\s+(\d+)', page_text):
        return (int(match.group(1)), int(match.group(2)))
    
    return None

"""
    Returns a tuple indicating the start and end page of the bill.
    None is returned if no bill boundary is detected.

    Args:
    - page_text: text content of the pdf page
    - start_page: starting page number of the current bill being processed

    Returns:
    - tuple of (start_page, end_page) if bill boundary detected, else None
    
    TODO:
    - maybe we dont need curr_page as page.number could be none?
"""
def determine_bill_split(
        page_text: str,
        start_page: int,
        curr_page: int,
        prev_account_number: Optional[str],
        prev_amount_due: Optional[str],
        prev_page_numbers: Optional[tuple[int, int]]
) -> tuple[Optional[tuple], Optional[str], Optional[str], Optional[tuple[int, int]]]:
    page_numbers = find_page_numbers(page_text)
    amount_due = find_amount_due(page_text)
    account_number = find_account_number(page_text)

    # skip first page
    if prev_account_number is None and prev_amount_due is None:
        return None, amount_due, account_number, page_numbers
    
    if "continued from previous page" in page_text:
        return None, amount_due, account_number, page_numbers

    if page_numbers and prev_page_numbers:
        curr_num, curr_total = page_numbers
        prev_num, prev_total = prev_page_numbers

        if curr_total == prev_total and curr_num == prev_num + 1:
            return None, amount_due, account_number, page_numbers
        
        if curr_num == 1 and (prev_num > 1 or prev_total == 1):
            return (start_page, curr_page - 1), amount_due, account_number, page_numbers
        
    if account_number and prev_account_number and prev_account_number != account_number:
        return (start_page, curr_page - 1), amount_due, account_number, page_numbers

    if amount_due and prev_amount_due and prev_amount_due != amount_due:
        return (start_page, curr_page - 1), amount_due, account_number, page_numbers

    return None, amount_due, account_number, page_numbers

"""
    Returns:
        A dict mapping bills to their page split, text, and type. (to return to user)
    """
def process_pdf(pdf_path, pages: tuple[int, int] | None= None) -> Dict | str:
    doc = pymupdf.open(pdf_path)
    dpi, max_dimensions = 300, 1500

    if pages:
        return extract_text_from_pages(doc, pages, dpi, max_dimensions)
    return extract_pdf_text(doc, dpi, max_dimensions)

"""    
    Returns:
    - A dict mapping bills to their page split, text, and type.

    TODO:
    - We should multithread this.
    - determine bill type code...
"""
def extract_pdf_text(doc: pymupdf.Document, dpi: int = 300, max_dimensions: int = 1500) -> Dict:
    bill_splits = {}
    bill_text = ""
    start_page, curr_page = 0, 0
    prev_amount_due, prev_account_number, prev_page_numbers = None, None, None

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
                
                img_array = np.array(image)
                res = get_ocr_client().predict(img_array)[0]['rec_texts']
                ocr_result.extend(res)
        else:
            # Render page as image and use OCR
            pix = page.get_pixmap(dpi=dpi) # type: ignore
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            image = resize_image_if_needed(image, max_dimensions)
                
            img_array = np.array(image)
            ocr_result = get_ocr_client().predict(img_array)[0]['rec_texts']     

        page_text += " ".join(ocr_result) + "\n"

        split_info, curr_amount_due, curr_account_number, curr_page_numbers = determine_bill_split(page_text.lower(), start_page, curr_page,
                                          prev_account_number,
                                          prev_amount_due, prev_page_numbers)
                
        if split_info:
            page_start, page_end = split_info
            # determine bill type here (To be updated)

            bill_splits[f"Bill_{len(bill_splits)}"] = {
                    "split": (page_start, page_end),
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
        if curr_page_numbers is not None:
            prev_page_numbers = curr_page_numbers

        curr_page += 1

    # capturing last bill 
    if bill_text.strip():
        # bill_type = determine_bill_type(bill_text)
        bill_splits[f"Bill_{len(bill_splits)}"] = {
                "split": (start_page, curr_page - 1),
                "type": "bill_type (to be updated)"
            }

    return bill_splits

def extract_text_from_pages(doc: Document, pages: tuple[int, int], dpi: int = 300, max_dimensions: int = 1500) -> str:
    """
    Extract text from specified pages of a PDF using embedded text and OCR as needed.

    Args:
        - doc: Document object representing the PDF
        - pages: Tuple indicating the start and end page numbers (inclusive)
    Returns:
        - Extracted text as a single string

    TODO: 
        - we should multithread this
    """
    text = ""
    for page_num in range(pages[0], pages[1] + 1):
        page = doc.load_page(page_num)
        embedded_text = page.get_text(sort=True).strip() # type: ignore

        if embedded_text:
            text += embedded_text + "\n"
            images = page.get_images(full=True)

            for img_info in images:
                xref = img_info[0]  # the XREF of the image
                base_image = doc.extract_image(xref)  # extract the image
                image_bytes = base_image["image"]     # the actual bytes
                
                image = Image.open(BytesIO(image_bytes)).convert("RGB")
                image = resize_image_if_needed(image, max_dimensions=1500)

                # Perform OCR on the image
                img_array = np.array(image)
                res = get_ocr_client().predict(img_array)[0]['rec_texts']
                text += " ".join(res) + "\n"

        else:
            # Render page as image and use OCR
            pix = page.get_pixmap(dpi=dpi) # type: ignore
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            image = resize_image_if_needed(image, max_dimensions=max_dimensions)

            # Perform OCR on the image
            img_array = np.array(image)
            ocr_result = get_ocr_client().predict(img_array)[0]['rec_texts']     
            text += " ".join(ocr_result) + "\n"
    return text

async def multithread(jobs: Dict) -> ParseBillResponse:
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
    res = defaultdict(dict)
    with ThreadPoolExecutor(max_workers=10) as ex:
        futures = []
        future_to_metadata = {}

        for file_name, file_info in jobs.items():
            for bill_id, bill_data in file_info.items():
                splits = bill_data['split']
                bill_schema, bill_template = determine_bill_type(bill_data['type'])

                # fetch pdf (mock object storage with local directory)
                pdf_path = Path(os.path.join(DIRECTORY, file_name))

                # extract text using the splits (maybe in the future use a cache?)
                text = process_pdf(pdf_path, pages=splits)

                future = ex.submit(parse_bill, text, bill_schema, bill_template)
                future_to_metadata[future] = (file_name, bill_id)
                futures.append(future)
        
        for f in as_completed(futures):
            file_name, bill_id = future_to_metadata[f]
            try:
                parsedBill = f.result()

                res[file_name][bill_id] = ParsedBillData(error=False, retryable=False, parsed_bill=parsedBill)
            except Exception as e:
                res[file_name][bill_id] = ParsedBillData(error=True, retryable=True, parsed_bill=str(e))

    return ParseBillResponse(data=res)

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
    try:
        result = get_openai_client().responses.parse(
            model=MODEL,
            input=[
                {"role": "system", "content": template},
                {"role": "user", "content": text},
            ],
            text_format=bill_schema
        )
    except Exception as e:
        raise e
    
    # TODO: deal with refused responses/invalid responses
    if result.output_parsed is None:
        raise Exception("Failed to parse bill with OpenAI.")

    return json.loads(result.output_parsed.json())
