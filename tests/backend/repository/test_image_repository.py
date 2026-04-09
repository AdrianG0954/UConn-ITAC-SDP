"""
Async integration tests for backend/repository/image_repository.py
Uses shared db_session from tests.backend.conftest.
Run with: pytest tests/backend/repository/test_image_repository.py -v
"""

import pytest

from backend.repository.image_repository import ImageObjectsRepository
from tests.backend.conftest import NON_EXISTING_ID, TEST_JOB, TEST_USER


@pytest.mark.asyncio
class TestImageObjectsRepositoryCreate:
    async def test_persists_image_and_loads_fields(self, db_session):
        repo = ImageObjectsRepository(db_session)

        image_id = await repo.create_image_object(
            job_id=TEST_JOB,
            pdf_name="test.pdf",
            size_bytes=1024,
            uploaded_by=TEST_USER,
            object_key="test_object_key",
        )
        assert image_id is not None
        await db_session.flush()

        image = await repo.get_image_object(TEST_USER, image_id)
        assert image is not None
        assert image.id == image_id
        assert image.job_id == TEST_JOB
        assert image.pdf_name == "test.pdf"
        assert image.size_bytes == 1024
        assert image.object_key == "test_object_key"

    async def test_raises_when_user_or_job_invalid(self, db_session):
        repo = ImageObjectsRepository(db_session)

        with pytest.raises(Exception):
            await repo.create_image_object(
                job_id=NON_EXISTING_ID,
                pdf_name="test.pdf",
                size_bytes=1024,
                uploaded_by=NON_EXISTING_ID,
                object_key="test_object_key",
            )
            await db_session.flush()

    async def test_duplicate_object_key_raises(self, db_session):
        repo = ImageObjectsRepository(db_session)

        image_id1 = await repo.create_image_object(
            job_id=TEST_JOB,
            pdf_name="test1.pdf",
            size_bytes=1024,
            uploaded_by=TEST_USER,
            object_key="duplicate_key",
        )
        await db_session.flush()
        assert image_id1 is not None

        with pytest.raises(Exception):
            await repo.create_image_object(
                job_id=TEST_JOB,
                pdf_name="test2.pdf",
                size_bytes=2048,
                uploaded_by=TEST_USER,
                object_key="duplicate_key",
            )
            await db_session.flush()


@pytest.mark.asyncio
class TestImageObjectsRepositoryGetImage:
    async def test_returns_row_for_existing_id(self, db_session):
        repo = ImageObjectsRepository(db_session)

        image_id = await repo.create_image_object(
            job_id=TEST_JOB,
            pdf_name="test.pdf",
            size_bytes=1024,
            uploaded_by=TEST_USER,
            object_key="test_object_key",
        )
        await db_session.flush()

        image = await repo.get_image_object(TEST_USER, image_id)
        assert image is not None
        assert image.id == image_id
        assert image.job_id == TEST_JOB
        assert image.pdf_name == "test.pdf"
        assert image.size_bytes == 1024
        assert image.object_key == "test_object_key"

    async def test_returns_none_for_missing_id(self, db_session):
        repo = ImageObjectsRepository(db_session)

        image = await repo.get_image_object(TEST_USER, NON_EXISTING_ID)
        assert image is None


@pytest.mark.asyncio
class TestImageObjectsRepositoryGetFromJob:
    async def test_lists_images_for_job(self, db_session):
        repo = ImageObjectsRepository(db_session)

        image_id = await repo.create_image_object(
            job_id=TEST_JOB,
            pdf_name="test.pdf",
            size_bytes=1024,
            uploaded_by=TEST_USER,
            object_key="test_object_key",
        )
        await db_session.flush()

        images = await repo.get_images_from_job_id(TEST_USER, TEST_JOB)
        assert len(images) == 1
        assert images[0].id == image_id
        assert images[0].job_id == TEST_JOB
        assert images[0].pdf_name == "test.pdf"
        assert images[0].size_bytes == 1024
        assert images[0].object_key == "test_object_key"

    async def test_empty_list_for_unknown_job(self, db_session):
        repo = ImageObjectsRepository(db_session)

        images = await repo.get_images_from_job_id(TEST_USER, NON_EXISTING_ID)
        assert len(images) == 0
