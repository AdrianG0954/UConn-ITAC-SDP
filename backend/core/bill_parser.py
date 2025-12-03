# filepath: /Users/adriangarcia/Desktop/cse_uconn/senior_design_project/SDP_13/backend/core/bill_parser.py
import os
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO

import numpy as np
import pymupdf
from dotenv import load_dotenv
from paddleocr import PaddleOCR
from PIL import Image

from backend.utils.helpers import determine_bill_type
from backend.models.prompts import MODEL

load_dotenv()
API_KEY = os.getenv("API_KEY")

# Initialize PaddleOCR once at module level for better performance
OCR_ENGINE = PaddleOCR(lang='en', text_rec_score_thresh=0.8)

def resize_image_if_needed(image: Image.Image, max_dimension: int = 1500) -> Image.Image:
    """
    Resize image if either dimension exceeds max_dimension while maintaining aspect ratio.
    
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

def multithread(client, jobs):
    '''
    simulate cache fetch for embedded text.
    the flow would grab embedded text from cache/storage, using user_id and pdf_name as keys.
    '''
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
                future = ex.submit(parse_bill, client, text, bill_schema, template)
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

def parse_bill(client, text, bill_schema, template):
    start = time.time()
    result = client.responses.parse(
        model=MODEL,
        input=[
            {"role": "system", "content": template},
            {"role": "user", "content": text},
        ],
        text_format=bill_schema
    )
    end = time.time()
    total_time = end - start

    return (
        result.output_parsed,
        total_time,
        result.usage.input_tokens,
        result.usage.output_tokens,
    )

def process_pdf(pdfPath, userId=None, pdfName=None) -> str:
    doc = pymupdf.open(pdfPath)
    return extract_pdf_text(doc=doc, dpi=150)


def extract_pdf_text(doc: pymupdf.Document, dpi: int = 200) -> str:
    """
    Extract text from PDF by trying embedded text first, then falling back to OCR.
    
    Args:
        doc: PyMuPDF Document object
        dpi: DPI for rendering pages (higher = better quality)
    
    Returns:
        Extracted text from all pages
    """
    final_text = ""
    max_dimensions = 1500  
    
    for page in doc:
        embedded_text = page.get_text(sort=True).strip() # type: ignore
        ocr_result = []
        
        if embedded_text:
            final_text += embedded_text + "\n"
            images = page.get_images(full=True)

            for img_info in images:
                xref = img_info[0]  # the XREF of the image
                base_image = doc.extract_image(xref)  # extract the image
                image_bytes = base_image["image"]     # the actual bytes
                
                image = Image.open(BytesIO(image_bytes)).convert("RGB")
                image = resize_image_if_needed(image, max_dimensions)

                # Perform OCR on the image
                img_array = np.array(image)
                res = OCR_ENGINE.predict(img_array)[0]['rec_texts']
                ocr_result.extend(res)
        else:
            # Render page as image and use OCR
            pix = page.get_pixmap(dpi=dpi) # type: ignore
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            image = resize_image_if_needed(image, max_dimensions)
                
            # Perform OCR on the image
            img_array = np.array(image)
            ocr_result = OCR_ENGINE.predict(img_array)[0]['rec_texts']            
        
        final_text += " ".join(ocr_result) + "\n"

    return final_text

if __name__ == "__main__":
    # Test with sample bill
    pdf_path = "/Users/adriangarcia/Desktop/cse_uconn/senior_design_project/SDP_13/sample_bills/CMP-MAY.pdf"
    doc = pymupdf.open(pdf_path)
    
    # Extract text
    text = extract_pdf_text(doc, dpi=150)
    
    # Print results
    print("\n" + "="*80)
    print("EXTRACTED TEXT:")
    print("="*80)
    print(text)
    print("="*80)