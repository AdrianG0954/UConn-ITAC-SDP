from fastapi import FastAPI
from contextlib import asynccontextmanager

from backend.config import _process_pool_executor

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    yield
    # Shutdown
    _process_pool_executor.shutdown(wait=True)

app = FastAPI(lifespan=lifespan)
