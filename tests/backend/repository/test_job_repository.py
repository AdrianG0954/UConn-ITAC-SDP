"""
Async integration tests for backend/repository/job_repository.py
Uses shared db_session from tests.backend.conftest.
Run with: pytest tests/backend/repository/test_job_repository.py -v
"""

import pytest
from sqlalchemy.exc import IntegrityError

from backend.db_models.jobs import JobStatusEnum
from backend.repository.job_repository import JobRepository
from tests.backend.conftest import NON_EXISTING_ID, TEST_USER


@pytest.mark.asyncio
class TestJobRepositoryCreate:
    async def test_persists_job_and_loads_fields(self, db_session):
        repo = JobRepository(db_session)

        job_id = await repo.create_job(
            name="test_job",
            created_by=TEST_USER,
            company_code="REPO_CREATE",
            status=JobStatusEnum.CLASSIFYING,
        )
        assert job_id is not None

        job = await repo.get_job(TEST_USER, job_id)
        assert job is not None
        assert job.id == job_id
        assert job.name == "test_job"
        assert job.created_by == TEST_USER
        assert job.company_code == "REPO_CREATE"
        assert job.status == JobStatusEnum.CLASSIFYING

    async def test_raises_when_created_by_invalid(self, db_session):
        repo = JobRepository(db_session)

        with pytest.raises(Exception):
            await repo.create_job(
                name="test_job",
                created_by=NON_EXISTING_ID,
                company_code="32112",
                status=JobStatusEnum.CLASSIFYING,
            )
            await db_session.flush()

    async def test_duplicate_company_code_same_user_raises(self, db_session):
        repo = JobRepository(db_session)
        await repo.create_job(
            name="first",
            created_by=TEST_USER,
            company_code="DUP_CC",
            status=JobStatusEnum.CLASSIFYING,
        )
        await db_session.flush()
        await repo.create_job(
            name="second",
            created_by=TEST_USER,
            company_code="DUP_CC",
            status=JobStatusEnum.CLASSIFYING,
        )
        with pytest.raises(IntegrityError):
            await db_session.flush()


@pytest.mark.asyncio
class TestJobRepositoryUpdate:
    async def test_updates_fields(self, db_session):
        repo = JobRepository(db_session)

        job_id = await repo.create_job(
            name="test_job",
            created_by=TEST_USER,
            company_code="REPO_UPDATE",
            status=JobStatusEnum.CLASSIFYING,
        )
        await db_session.flush()

        updated = await repo.update_job(
            TEST_USER,
            job_id,
            name="test_job_updated",
            status=JobStatusEnum.COMPLETE,
        )
        assert updated is not None

        updated_job = await repo.get_job(TEST_USER, job_id)
        assert updated_job is not None
        assert updated_job.id == job_id
        assert updated_job.name == "test_job_updated"
        assert updated_job.created_by == TEST_USER
        assert updated_job.company_code == "REPO_UPDATE"
        assert updated_job.status == JobStatusEnum.COMPLETE

    async def test_returns_none_for_missing_job_id(self, db_session):
        repo = JobRepository(db_session)

        updated = await repo.update_job(
            TEST_USER,
            NON_EXISTING_ID,
            status=JobStatusEnum.COMPLETE,
        )
        assert updated is None


@pytest.mark.asyncio
class TestJobRepositoryDelete:
    async def test_deletes_existing_job(self, db_session):
        repo = JobRepository(db_session)

        job_id = await repo.create_job(
            name="test_job",
            created_by=TEST_USER,
            company_code="REPO_DELETE",
            status=JobStatusEnum.CLASSIFYING,
        )
        await db_session.flush()

        await repo.delete_job(job_id)

        deleted_job = await repo.get_job(TEST_USER, job_id)
        assert deleted_job is None

    async def test_delete_missing_job_does_not_raise(self, db_session):
        repo = JobRepository(db_session)

        await repo.delete_job(NON_EXISTING_ID)


@pytest.mark.asyncio
class TestJobRepositoryGet:
    async def test_returns_row_for_existing_job(self, db_session):
        repo = JobRepository(db_session)

        job_id = await repo.create_job(
            name="test_job",
            created_by=TEST_USER,
            company_code="REPO_GET",
            status=JobStatusEnum.CLASSIFYING,
        )
        await db_session.flush()

        job = await repo.get_job(TEST_USER, job_id)
        assert job is not None
        assert job.id == job_id
        assert job.name == "test_job"
        assert job.created_by == TEST_USER
        assert job.company_code == "REPO_GET"
        assert job.status == JobStatusEnum.CLASSIFYING

    async def test_returns_none_for_missing_job(self, db_session):
        repo = JobRepository(db_session)

        job = await repo.get_job(TEST_USER, NON_EXISTING_ID)
        assert job is None
