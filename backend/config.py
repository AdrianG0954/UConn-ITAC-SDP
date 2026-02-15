import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

# TODO: update to use gpu if present
from paddleocr import PaddleOCR
from concurrent.futures import ProcessPoolExecutor
import boto3

load_dotenv()

max_workers = max(2, (os.cpu_count() or 4) // 2)
# max_workers = os.cpu_count() or 4 
_process_pool_executor = ProcessPoolExecutor(max_workers=max_workers)

# Initialize Boto3 S3 client
s3_client = boto3.client(
    "s3",
    endpoint_url=os.getenv("MINIO_ENDPOINT"),
    region_name="us-east-1",
    aws_access_key_id=os.getenv("MINIO_ACCESS_KEY"),
    aws_secret_access_key=os.getenv("MINIO_SECRET_KEY")
)

# Lazy loading - clients are initialized only when first accessed
_openai_client = None
_batch_openai_client = None
_ocr_client = None

def get_openai_client():
    """Get or create the OpenAI client (lazy loaded)"""
    global _openai_client
    if _openai_client is None:
        _openai_client = OpenAI(api_key=os.getenv("API_KEY"))
    return _openai_client

def get_batch_openai_client():
    """Get or create the batch OpenAI client (lazy loaded)"""
    global _batch_openai_client
    if _batch_openai_client is None:
        _batch_openai_client = OpenAI(api_key=os.getenv("BATCH_API_KEY"))
    return _batch_openai_client

def get_ocr_client():
    """Get or create the OCR client (lazy loaded)"""
    global _ocr_client
    if _ocr_client is None:
        _ocr_client = PaddleOCR(use_textline_orientation=True, text_det_limit_side_len = 1500,
                                text_det_limit_type = "max", text_rec_score_thresh=0.7, lang='en')
    return _ocr_client

# For backward compatibility - these work as module attributes
OPENAI_CLIENT = get_openai_client
BATCH_OPENAI_CLIENT = get_batch_openai_client
OCR_CLIENT = get_ocr_client  

# we are using a local directory as mock object storage (FOR NOW)
BASE_DIR = Path(__file__).resolve().parent
DIRECTORY = BASE_DIR / "../mock_object_storage"
MODEL = "gpt-5-mini"

# Constants 
MAX_PDF_SIZE = 15000000 #bytes 
MAX_UPLOAD_LIMIT = 22