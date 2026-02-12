from fastapi import FastAPI
from contextlib import asynccontextmanager

from backend.config import _process_pool_executor, s3_client

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    yield
    # Shutdown
    _process_pool_executor.shutdown(wait=True)
    s3_client.close()

app = FastAPI(lifespan=lifespan)
