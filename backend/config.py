import os
from typing import cast 

from dotenv import load_dotenv
from openai import AsyncOpenAI
from paddleocr import PaddleOCR
from concurrent.futures import ProcessPoolExecutor
import aioboto3
import boto3

load_dotenv()

# OCR happens inside tasks executed by this process pool.
# To avoid multi-worker OCR memory spikes (especially when moved to GPU later),
# keep the pool size conservative.
max_workers = int(os.getenv("PROCESS_POOL_MAX_WORKERS", "2"))
_process_pool_executor = ProcessPoolExecutor(max_workers=max_workers)

# Reuse one aioboto3 session to avoid per-call session creation overhead.
_async_s3_session = aioboto3.Session()

# Lazy loading - clients are initialized only when first accessed
_openai_client = None
_batch_openai_client = None
_ocr_client = None

def get_async_s3_client():
    return _async_s3_session.client(
        "s3",
        endpoint_url=os.getenv("MINIO_ENDPOINT"),
        region_name="us-east-1",
        aws_access_key_id=os.getenv("MINIO_ROOT_USER"),
        aws_secret_access_key=os.getenv("MINIO_ROOT_PASSWORD")
    )

def get_sync_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=os.getenv("MINIO_ENDPOINT"),
        region_name="us-east-1",
        aws_access_key_id=os.getenv("MINIO_ROOT_USER"),
        aws_secret_access_key=os.getenv("MINIO_ROOT_PASSWORD")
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

# Global runtime toggle for PaddleOCR (admin sets via API; affects all users on this API process).
# Passed explicitly into ProcessPoolExecutor jobs so workers see the value from the parent process.
OCR_ENABLED: bool = True


def get_ocr_enabled_for_job() -> bool:
    """Read the current global OCR flag (call in the API process right before run_in_executor)."""
    return bool(OCR_ENABLED)


SECRET_KEY = cast(str,os.getenv("SECRET_KEY"))
assert SECRET_KEY is not None, "SECRET_KEY must be set in environment"

ALGORITHM = cast(str,os.getenv("ALGORITHM"))
assert ALGORITHM is not None, "ALGORITHM must be set in environment"

ACCESS_TOKEN_EXPIRE_MINUTES = int(cast(str,os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES")))
assert ACCESS_TOKEN_EXPIRE_MINUTES is not None, "ACCESS_TOKEN_EXPIRE_MINUTES must be set in environment"
