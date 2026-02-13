import os
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine, AsyncSession
from dotenv import load_dotenv


load_dotenv()

_db_url = os.getenv("ASYNC_DATABASE_URL")
assert _db_url is not None, "ASYNC_DATABASE_URL must be set"
_engine = create_async_engine(_db_url)
_db_session_maker = None

def _get_session_maker():
    global _db_session_maker
    if _db_session_maker is None:
        _db_session_maker = async_sessionmaker(bind=_engine, expire_on_commit=False)
    return _db_session_maker

@asynccontextmanager
async def get_db_session():
    """Provide a transactional scope around a series of operations.""" 
    session: AsyncSession = _get_session_maker()()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()
