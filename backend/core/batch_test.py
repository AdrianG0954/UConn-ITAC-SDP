# testing batch processing with openai api
import json
from time import sleep
from openai import OpenAI
from pprint import pprint
import os
from dotenv import load_dotenv
from backend.models.prompts import ELECTRIC_LLM_TEMPLATE, GAS_LLM_TEMPLATE, WATER_LLM_TEMPLATE
from backend.models.schemas import ElectricityBill, GasBill, WaterBill, ElectricityBillJson
from backend.integration.measure_accuracy import gather_truth
from backend.utils.helpers import determine_bill_type

load_dotenv()
API_KEY = os.getenv("API_KEY")
BATCH_API_KEY = os.getenv("BATCH_API_KEY")
MODEL = "gpt-5-mini"
client = OpenAI(api_key=BATCH_API_KEY)

# generates a jsonl file from a list of dictionaries
def generate_json_file(data, filename="requests.jsonl"):
    for billType, billList in data.items():
        with open(filename, 'w') as f:
            for i, (pdfName, currPdf, currTruth, finalText) in enumerate(billList):
                if billType == "Electric":
                    template = ELECTRIC_LLM_TEMPLATE
                    schema = ElectricityBillJson
                elif billType == "Water":
                    template = WATER_LLM_TEMPLATE
                    schema = WaterBill.model_json_schema()
                else:
                    template = GAS_LLM_TEMPLATE
                    schema = GasBill.model_json_schema()
                
                request_dict = {
                    "custom_id": f"request-{i + 1}",
                    "method": "POST",
                    "url": "/v1/responses",
                    "body": {
                        "model": "gpt-5-mini",
                        "input": [
                            {"role": "system", "content": template},
                            {"role": "user", "content": finalText}
                        ],
                        "text": {
                            "format": {
                                "type": "json_schema",
                                "name": "utilityBill",
                                "schema": schema,
                                "strict": True
                            }
                        }
                    }
                }

                f.write(f"{json.dumps(request_dict)}\n")

def batch_request(json_file):
    batch_input_file = client.files.create(
        file=open(json_file, "rb"),
        purpose="batch"
    )

    batch_input_file_id = batch_input_file.id
    pprint(batch_input_file_id)
    batch = client.batches.create(
        input_file_id=batch_input_file_id,
        endpoint="/v1/responses",
        completion_window="24h",
        metadata={
            "description": "parsing utility bills"
        }
    )

    return batch

def poll_batch(batch_id):
    while True:
        batch = client.batches.retrieve(batch_id)
        pprint(f"current batch status: {batch.status}")
        if batch.status == "completed":
            return batch
        elif batch.status == "failed":
            raise Exception(f"Batch failed: {batch.errors}")
        sleep(2)

def main():
    truthPath = ""
    singleBillPath = "/Users/adriangarcia/Desktop/cse_uconn/senior_design_project/test/truth"
    includeTypes = ["Electric"]
    bills = gather_truth(truthPath=singleBillPath, includeTypes=includeTypes)
    generate_json_file(bills, filename="requests.jsonl")
    batch = batch_request(json_file="requests.jsonl")
    batch_id = batch.id
    completed_batch = poll_batch(batch_id)
    pprint(completed_batch)

    # file = client.files.content(file_id="file-QQiwneLK64jZdyojBCmB8a")

    # pprint(file.text)

if __name__ == "__main__":
    main()
