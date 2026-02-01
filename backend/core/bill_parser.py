import datetime
from io import BytesIO

import pymupdf
import numpy as np
from PIL import Image
from typing import Optional, Dict
from pymupdf import Document

from backend.core.config import get_ocr_client
from backend.models.helpers import determine_bill_type
from backend.endpoints.schemas import BillType, BillInfo
from backend.core.helpers import (
    resize_image_if_needed, 
    find_amount_due, 
    find_account_number, 
    find_page_numbers,
    find_bill_date
)

def process_pdf(pdf_path, pages: tuple[int, int] | None = None) -> Dict[str, BillInfo] | str:
    """
    Returns:
    A dict mapping bills to their page split, text, and type. (to return to user)
    """
    doc = pymupdf.open(pdf_path)
    dpi, max_dimensions = 300, 1500

    if pages:
        return extract_text_from_pages(doc, pages, dpi, max_dimensions)
    return extract_text_from_pdf(doc, dpi, max_dimensions)

def extract_text_from_pdf(doc: pymupdf.Document, dpi: int = 300, max_dimensions: int = 1500) -> Dict[str, BillInfo]:
    bill_splits = {}
    bill_text = ""
    start_page, curr_page = 0, 0
    prev_amount_due, prev_account_number = None, None
    prev_page_numbers, prev_statement_date = None, None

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
            print(img_array.shape)
            a = get_ocr_client()
            print(a)
            try:
                ocr_result = a.predict(img_array)
            except Exception as e:
                import traceback
                traceback.print_exc()
                raise
         
            print(ocr_result)
            print(ocr_result[0])
            print(ocr_result[0]['rec_texts'])

        page_text += " ".join(ocr_result) + "\n"

        split_info, curr_amount_due, curr_account_number, curr_page_numbers, curr_statement_date = determine_bill_split(page_text.lower(), start_page, curr_page,
                                          prev_account_number,
                                          prev_amount_due, prev_page_numbers, prev_statement_date)
        if split_info:
            page_start, page_end = split_info
            bill_type_enum, confidence = determine_bill_type(bill_text)

            bill_splits[f"Bill_{len(bill_splits)}"] = BillInfo(
                split=(page_start, page_end),
                bill_type=BillType(name=bill_type_enum.name, confidence=confidence)
            )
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
        if curr_statement_date is not None:
            prev_statement_date = curr_statement_date

        curr_page += 1

    # capturing last bill 
    if bill_text.strip():
        bill_type_enum, confidence = determine_bill_type(bill_text)
        bill_splits[f"Bill_{len(bill_splits)}"] = BillInfo(
            split=(start_page, curr_page - 1),
            bill_type=BillType(name=bill_type_enum.name, confidence=confidence)
        )

    return bill_splits

def extract_text_from_pages(doc: Document, pages: tuple[int, int], dpi: int = 300, max_dimensions: int = 1500) -> str:
    """
    Extract text from specified pages of a PDF using embedded text and OCR as needed.

    Args:
        - doc: Document object representing the PDF
        - pages: Tuple indicating the start and end page numbers (inclusive)
    Returns:
        - Extracted text as a single string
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

def determine_bill_split(
        page_text: str,
        start_page: int,
        curr_page: int,
        prev_account_number: Optional[str],
        prev_amount_due: Optional[str],
        prev_page_numbers: Optional[tuple[int, int]],
        prev_statement_date: Optional[datetime.date]
) -> tuple[Optional[tuple], Optional[str], Optional[str], Optional[tuple[int, int]], Optional[datetime.date]]:
    """
    Returns a tuple indicating the start and end page of the bill.
    None is returned if no bill boundary is detected.

    Args:
    - page_text: text content of the pdf page
    - start_page: starting page number of the current bill being processed
    - curr_page: current page number being processed
    - previous variables to compare against

    Returns:
    - tuple containing split info, and found data to update prev variables
    """
    page_numbers = find_page_numbers(page_text)
    amount_due = find_amount_due(page_text)
    account_number = find_account_number(page_text)
    statement_date = find_bill_date(page_text)
    score, split_threshold = 0, 5

    # skip first page
    if prev_account_number is None and prev_amount_due is None:
        return None, amount_due, account_number, page_numbers, statement_date

    if "continued from previous page" in page_text:
        return None, amount_due, account_number, page_numbers, statement_date

    if page_numbers and prev_page_numbers:
        curr_num, curr_total = page_numbers
        prev_num, prev_total = prev_page_numbers

        if curr_total == prev_total and curr_num > prev_num:
            return None, amount_due, account_number, page_numbers, statement_date

        if curr_num == 1 and (prev_num > 1 or prev_total == 1):
            score += 5
    
    if account_number and prev_account_number and prev_account_number != account_number:
        score += 5

    if amount_due and prev_amount_due and prev_amount_due != amount_due:
        score += 3

    if statement_date and prev_statement_date and prev_statement_date != statement_date:
        score += 3

    if score >= split_threshold:
        return (start_page, curr_page - 1), amount_due, account_number, page_numbers, statement_date
    return None, amount_due, account_number, page_numbers, statement_date 
    