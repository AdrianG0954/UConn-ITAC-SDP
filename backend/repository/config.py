import os
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from dotenv import load_dotenv

load_dotenv()

_db_url = os.getenv("ASYNC_DATABASE_URL")
assert _db_url is not None, "ASYNC_DATABASE_URL must be set"
_engine = create_async_engine(_db_url)
_db_session_maker = async_sessionmaker(bind=_engine, expire_on_commit=False)

@asynccontextmanager
async def get_db_session():
    """
    Provide a transactional scope around a series of operations.
    NOTE:
    - Used for concurrent DB operations as sessions are not Thread-safe.
    """

    async with _db_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
