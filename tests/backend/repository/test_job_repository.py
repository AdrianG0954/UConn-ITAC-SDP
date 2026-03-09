"""Tests for JobRepository"""
import pytest

from backend.db_models.jobs import JobStatusEnum
from backend.repository.job_repository import JobRepository
from tests.backend.conftest import TEST_USER, NON_EXISTING_ID


@pytest.mark.asyncio
async def test_create_job(db_session):
    """Test job creation with valid and invalid users"""
    repo = JobRepository(db_session)
    
    # Test successful job creation
    job_id = await repo.create_job(
        name="test_job",
        created_by=TEST_USER,
        year=2024,
        company_code="TEST",
        status=JobStatusEnum.CLASSIFYING
    )
    assert job_id is not None
    
    job = await repo.get_job(job_id)
    assert job is not None
    assert job.id == job_id
    assert job.name == "test_job"
    assert job.created_by == TEST_USER
    assert job.year == 2024
    assert job.company_code == "TEST"
    assert job.status == JobStatusEnum.CLASSIFYING

    # Test job creation with non-existing user
    with pytest.raises(Exception):
        job_id = await repo.create_job(
            name="test_job",
            created_by=NON_EXISTING_ID,
            year=2024,
            company_code="32112",
            status=JobStatusEnum.CLASSIFYING
        )
        # flush to raise exception (if any)
        await db_session.flush()


@pytest.mark.asyncio
async def test_update_job(db_session):
    repo = JobRepository(db_session)

    # Create a job to update
    job_id = await repo.create_job(
        name="test_job",
        created_by=TEST_USER,
        year=2024,
        company_code="TEST",
        status=JobStatusEnum.CLASSIFYING
    )
    await db_session.flush()

    updated = await repo.update_job(job_id, name="test_job_updated", status=JobStatusEnum.COMPLETE, year=2025, company_code="TEST_UPDATED")
    assert updated is not None

    # fetch updated job
    updated_job = await repo.get_job(job_id)
    assert updated_job is not None
    assert updated_job.id == job_id
    assert updated_job.name == "test_job_updated"
    assert updated_job.created_by == TEST_USER
    assert updated_job.year == 2025
    assert updated_job.company_code == "TEST_UPDATED"
    assert updated_job.status == JobStatusEnum.COMPLETE

    # Test updating with non-existing job
    updated = await repo.update_job(
        job_id=NON_EXISTING_ID,
        status=JobStatusEnum.COMPLETE,
        year=2025,
        company_code="TEST_UPDATED"
    )
    assert updated is None


@pytest.mark.asyncio
async def test_delete_job(db_session):
    repo = JobRepository(db_session)

    # Create a job to delete
    job_id = await repo.create_job(
        name="test_job",
        created_by=TEST_USER,
        year=2024,
        company_code="TEST",
        status=JobStatusEnum.CLASSIFYING
    )
    await db_session.flush()

    await repo.delete_job(job_id)

    # Verify job is deleted
    deleted_job = await repo.get_job(job_id)
    assert deleted_job is None

    # Test deleting non-existing job (should not raise exception)
    await repo.delete_job(NON_EXISTING_ID)
    assert True # If we reach this point without exception, the test passes


@pytest.mark.asyncio
async def test_get_job(db_session):
    repo = JobRepository(db_session)

    # Create a job to retrieve
    job_id = await repo.create_job(
        name="test_job",
        created_by=TEST_USER,
        year=2024,
        company_code="TEST",
        status=JobStatusEnum.CLASSIFYING
    )
    await db_session.flush()

    # Test retrieving the job
    job = await repo.get_job(job_id)
    assert job is not None
    assert job.id == job_id
    assert job.name == "test_job"
    assert job.created_by == TEST_USER
    assert job.year == 2024
    assert job.company_code == "TEST"
    assert job.status == JobStatusEnum.CLASSIFYING

    # Test retrieving a non-existing job
    job = await repo.get_job(NON_EXISTING_ID)
    assert job is None
