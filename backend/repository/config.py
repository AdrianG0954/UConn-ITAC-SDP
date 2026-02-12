import os

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from dotenv import load_dotenv


load_dotenv()

_db_url = os.getenv("ASYNC_DATABASE_URL")
assert _db_url is not None, "ASYNC_DATABASE_URL must be set"
_engine = create_async_engine(_db_url)
_db_session = None

def get_db_session():
    global _db_session
    if _db_session is None:
        _db_session = async_sessionmaker(bind=_engine)
    return _db_session()
