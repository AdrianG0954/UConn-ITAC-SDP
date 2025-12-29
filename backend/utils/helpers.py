# from collections import defaultdict
# from concurrent.futures import ThreadPoolExecutor, as_completed

# from backend.core.bill_parser import process_pdf, parse_bill
from backend.models.schemas import ElectricityBill, GasBill, WaterBill
from backend.models.prompts import ELECTRIC_LLM_TEMPLATE, GAS_LLM_TEMPLATE, WATER_LLM_TEMPLATE

# TODO: update with Ryans code
def determine_bill_type(billType: str) -> tuple:
    if billType.lower() == "electric":
        bill_schema = ElectricityBill
        template = ELECTRIC_LLM_TEMPLATE
    elif billType.lower() == "water":
        bill_schema = WaterBill
        template = WATER_LLM_TEMPLATE
    elif billType.lower() == "gas":
        bill_schema = GasBill
        template = GAS_LLM_TEMPLATE
    else:
        # Would be for MISC/OTHER types
        # TODO: define a generic schema and template
        bill_schema = ElectricityBill
        template = ELECTRIC_LLM_TEMPLATE

    return bill_schema, template


# async def multithread_old(jobs):
#     """
#     **OLD MULTI THREAD CODE. CAN BE USEFUL SO WILL LEAVE HERE FOR NOW.**

#     using multithreading, this code sends multiple requests to OpenAPI
#     to parse bills concurrently.

#     input: jobs to process (subject to change based on implementation) 

#     Args:
#         jobs: dict of bill types to list of pdf names (subject to change)
    
#     Returns:
#         parsed bills as dict of bill types to dict of pdf names to parsed data (subject to change)
    
#     TODO:
#         - implement error handling for failed requests
#     """
#     parsedBills = defaultdict(dict)
#     with ThreadPoolExecutor(max_workers=10) as ex:
#          # list of requests
#         futures = []
        
#         # map future to metadata output
#         future_to_metadata = {} 
        
#         for billType, billList in jobs.items():
#             for pdfName in billList:
#                 # simulate cache fetch
#                 pdfPath = pdfName # TODO: replace with path to pdf locally
#                 text = process_pdf(pdfPath)
#                 bill_schema, template = determine_bill_type(billType)
#                 future = ex.submit(parse_bill, text, bill_schema, template)
#                 future_to_metadata[future] = (billType, pdfName)
#                 futures.append(future)

#         for f in as_completed(futures):
#             if f.exception():
#                 # ERROR PROCESSING WOULD BE HERE
#                 # POSSIBLE PROPAGATION TO THE USER/LOGGING
#                 print(f"Error processing bill: {f.exception()}")
#                 continue

#             try:
#                 parsedBill, totalTime, inputTokens, outputTokens = f.result()
#                 billType, pdfName = future_to_metadata[f]
#                 parsedBills[billType][pdfName] = (parsedBill, totalTime, inputTokens, outputTokens)
#             except Exception as e:
#                 # ERROR PROCESSING WOULD BE HERE
#                 # POSSIBLE PROPAGATION TO THE USER/LOGGING
#                 print(f"Error processing bill: {e}")
#                 continue

#     return parsedBills
