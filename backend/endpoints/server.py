import os
import asyncio 

from fastapi import FastAPI
import redis.asyncio as aioredis
from dotenv import load_dotenv

from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from contextlib import asynccontextmanager

from backend.config import _process_pool_executor
from backend.repository.config import _db_session_maker

load_dotenv()

# Constants 
MAX_PDF_SIZE = 1024 * 1024 * 100  # 100 MB
MAX_UPLOAD_LIMIT = 50

# Idempotency-Key only dedupes concurrent parses; completed parses remove the lock so the same key may be reused.
PARSE_IDEMPOTENCY_REDIS_PREFIX = "parse:idempotency:"
CLASSIFY_IDEMPOTENCY_REDIS_PREFIX = "classify:idempotency:"

# Create-job lock while work runs (crash orphans expire); cached success replay TTL.
IDEMPOTENCY_LOCK_TTL_SEC = 60 * 60 * 24
IDEMPOTENCY_RESULT_TTL_SEC = 60 * 20

redis_client = None
security = HTTPBearer()

async def request_db_session():
    """Provide a transactional scope around a series of operations.""" 
    async with _db_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global redis_client
    redis_client = aioredis.Redis(host=os.getenv("REDIS_HOST", ""), port=int(os.getenv("REDIS_PORT", "6379")), decode_responses=True)
    yield
    # Shutdown
    _process_pool_executor.shutdown(wait=True)

# Create FastAPI app and add CORS middleware
app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],    # Allow requests from the frontend
    allow_credentials=True,                     # Allow credentials (cookies, authorization headers, etc.)
    allow_methods=["*"],                        # Allows all HTTP methods (GET, POST, etc.)
    allow_headers=["*"],                        # Allows all headers
    expose_headers=["x-pdf-name"],              # Expose the header to frontend
)
