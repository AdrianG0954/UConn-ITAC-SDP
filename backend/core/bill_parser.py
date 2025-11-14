# Using the LLM to parse the text output
import time
from collections import defaultdict
import pymupdf
from concurrent.futures import ThreadPoolExecutor, as_completed
from backend.models.prompts import MODEL
from backend.utils.helpers import determine_bill_type
"""
jobs example:
jobs = {
    "Electric": [
        "pdf_name"
    ],
    "Water": [
        "pdf_name"
    ],
    "Gas": [
        "pdf_name"
    ],
    "Other": [
        "pdf_name"
    ]
}

parsedBills = {
    "Electric": {
        "pdf_name": (parsed_bill, total_time, input_tokens, output_tokens),
        ...
        },
    "Water": {
        "pdf_name": (parsed_bill, total_time, input_tokens, output_tokens)
        },
    "Gas": {
        "pdf_name": (parsed_bill, total_time, input_tokens, output_tokens)
        },
    "Other": {
        "pdf_name": (parsed_bill, total_time, input_tokens, output_tokens)
    }
}
"""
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
                text = fetch_embedded_text(pdfPath)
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

def fetch_embedded_text(pdfPath, userId=None, pdfName=None) -> str:
    # simulate fetch from cache/storage
    doc = pymupdf.open(pdfPath)
    return extract_embedded_text(doc=doc)

def extract_embedded_text(doc: pymupdf.Document) -> str:
    finalText = ""
    for page in doc:
        text = page.get_text(sort=True).strip() 
        finalText += text + "\n"

    return finalText