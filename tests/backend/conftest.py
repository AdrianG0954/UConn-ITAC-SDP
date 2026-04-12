"""Pytest pulls fixtures from this file to use in tests"""
from uuid import UUID

import pytest
import pytest_asyncio
from pytest_postgresql import factories
from pytest_postgresql.janitor import DatabaseJanitor
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from backend.db_models.jobs import Jobs, JobStatusEnum
from backend.db_models.users import Users
from backend.db_models.images import ImageObjects
from backend.db_models.bills import Bills
from backend.db_models.analysis import Analysis

test_db = factories.postgresql_proc(port=None, dbname="test_db")
TEST_JOB = UUID("00000000-0000-0000-0000-000000000001")
TEST_USER = UUID("00000000-0000-0000-0000-000000000002")
NON_EXISTING_ID = UUID("00000000-0000-0000-0000-000000000000")


@pytest_asyncio.fixture(scope="session")
async def db_engine(test_db):
    """Async database engine for testing"""
    pg_host = test_db.host
    pg_port = test_db.port
    pg_user = test_db.user
    pg_password = test_db.password
    pg_dbname = test_db.dbname

    with DatabaseJanitor(
        user=pg_user,
        host=pg_host,
        port=pg_port,
        dbname=pg_dbname,
        version=test_db.version,
        password=pg_password
    ):
        connection_str = f"postgresql+asyncpg://{pg_user}:{pg_password}@{pg_host}:{pg_port}/{pg_dbname}"
        engine = create_async_engine(connection_str)

        async with engine.begin() as conn:
            await conn.run_sync(Users.metadata.create_all)
            await conn.run_sync(Jobs.metadata.create_all)
            await conn.run_sync(ImageObjects.metadata.create_all)
            await conn.run_sync(Bills.metadata.create_all)
            await conn.run_sync(Analysis.metadata.create_all)

        yield engine

        await engine.dispose()


@pytest.fixture(scope="session")
def session_factory(db_engine):
    """Create async session factory"""
    return async_sessionmaker(bind=db_engine, expire_on_commit=False, class_=AsyncSession)


@pytest_asyncio.fixture(scope="session")
async def create_sample_user(db_engine):
    """Create a sample user for testing"""
    async with db_engine.begin() as conn:
        await conn.execute(
            insert(Users).values(
                id=TEST_USER,
                email="testuser@example.com",
                first_name = "John",
                last_name="Doe",
                password_hash="hashed_password",
                is_active=True
            )
        )


@pytest_asyncio.fixture(scope="session")
async def create_sample_job(db_engine, create_sample_user):
    """Create a sample job for testing"""
    async with db_engine.begin() as conn:
        await conn.execute(
            insert(Jobs).values(
                id=TEST_JOB,
                name="test_job",
                created_by=TEST_USER,
                company_code="TEST",
                status=JobStatusEnum.CLASSIFYING
            )
        )

@pytest_asyncio.fixture(scope="function")
async def db_session(session_factory, create_sample_user, create_sample_job):
    """Provide a clean database session for each test"""
    async with session_factory() as session:
        yield session
