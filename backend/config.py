import os

from dotenv import load_dotenv
from openai import AsyncOpenAI
# TODO: update to use gpu if present
from paddleocr import PaddleOCR
from concurrent.futures import ProcessPoolExecutor
import aioboto3

load_dotenv()

max_workers = os.cpu_count() or 4
_process_pool_executor = ProcessPoolExecutor(max_workers=max_workers)

# Initialize Boto3 S3 client
_s3_session = aioboto3.Session()

# Lazy loading - clients are initialized only when first accessed
_openai_client = None
_batch_openai_client = None
_ocr_client = None

def get_s3_client():
    return _s3_session.client(
        "s3",
        endpoint_url=os.getenv("MINIO_ENDPOINT"),
        region_name="us-east-1",
        aws_access_key_id=os.getenv("MINIO_ACCESS_KEY"),
        aws_secret_access_key=os.getenv("MINIO_SECRET_KEY")
    )

def get_bucket_name() -> str:
    """Get the S3/MinIO bucket name from environment"""
    return os.getenv("MINIO_BUCKET_NAME", "sdp13-test")

def get_openai_client():
    """Get or create the OpenAI client (lazy loaded)"""
    global _openai_client
    if _openai_client is None:
        _openai_client = AsyncOpenAI(api_key=os.getenv("API_KEY"))
    return _openai_client

def get_batch_openai_client():
    """Get or create the batch OpenAI client (lazy loaded)"""
    global _batch_openai_client
    if _batch_openai_client is None:
        _batch_openai_client = AsyncOpenAI(api_key=os.getenv("BATCH_API_KEY"))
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
MODEL = "gpt-5-mini"
