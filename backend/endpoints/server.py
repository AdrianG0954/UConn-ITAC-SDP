import asyncio 

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from backend.config import _process_pool_executor
from backend.repository.config import _db_session_maker

# Constants 
MAX_PDF_SIZE = 3000000 #bytes 
MAX_UPLOAD_LIMIT = 22

lock = asyncio.Lock()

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
    yield
    # Shutdown
    _process_pool_executor.shutdown(wait=True)

app = FastAPI(lifespan=lifespan)
# Allow public access from any origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],          # Allows all HTTP methods (GET, POST, etc.)
    allow_headers=["*"],          # Allows all headers
    expose_headers=["x-pdf-name"],   # ✅ THIS exposes the header to JS
)