"""Tests for Image Repository"""
import pytest

from backend.repository.image_repository import ImageObjectsRepository
from tests.backend.conftest import TEST_USER, TEST_JOB, NON_EXISTING_ID

@pytest.mark.asyncio
async def test_create_image(db_session):
    """Test image creation with valid and invalid users"""
    repo = ImageObjectsRepository(db_session)

    # Test successful image creation
    image_id = await repo.create_image_object(
        job_id=TEST_JOB,
        pdf_name="test.pdf",
        size_bytes=1024,
        uploaded_by=TEST_USER,
        object_key="test_object_key"
    )
    assert image_id is not None
    await db_session.flush()

    image = await repo.get_image_object(image_id)
    assert image is not None
    assert image.id == image_id
    assert image.job_id == TEST_JOB
    assert image.pdf_name == "test.pdf"
    assert image.size_bytes == 1024
    assert image.object_key == "test_object_key"

    # Test image creation with non-existing user
    with pytest.raises(Exception):
        image_id = await repo.create_image_object(
            job_id=NON_EXISTING_ID,
            pdf_name="test.pdf",
            size_bytes=1024,
            uploaded_by=NON_EXISTING_ID,
            object_key="test_object_key"
        )
        # flush to raise exception (if any)
        await db_session.flush()


@pytest.mark.asyncio
async def test_get_image(db_session):
    """Test getting an image by ID"""
    repo = ImageObjectsRepository(db_session)

    # Create a test image
    image_id = await repo.create_image_object(
        job_id=TEST_JOB,
        pdf_name="test.pdf",
        size_bytes=1024,
        uploaded_by=TEST_USER,
        object_key="test_object_key"
    )
    await db_session.flush()

    # Test getting the image
    image = await repo.get_image_object(image_id)
    assert image is not None
    assert image.id == image_id
    assert image.job_id == TEST_JOB
    assert image.pdf_name == "test.pdf"
    assert image.size_bytes == 1024
    assert image.object_key == "test_object_key"

    # Test getting a non-existing image
    image = await repo.get_image_object(NON_EXISTING_ID)
    assert image is None


@pytest.mark.asyncio
async def test_create_image_duplicate_object_key(db_session):
    """Test that creating images with duplicate object_key raises an exception"""
    repo = ImageObjectsRepository(db_session)

    # Create first image
    image_id1 = await repo.create_image_object(
        job_id=TEST_JOB,
        pdf_name="test1.pdf",
        size_bytes=1024,
        uploaded_by=TEST_USER,
        object_key="duplicate_key"
    )
    await db_session.flush()
    assert image_id1 is not None

    # Try to create a second image with the same object_key (should raise exception)
    with pytest.raises(Exception):
        image_id2 = await repo.create_image_object(
            job_id=TEST_JOB,
            pdf_name="test2.pdf",
            size_bytes=2048,
            uploaded_by=TEST_USER,
            object_key="duplicate_key"
        )
        # flush to raise exception (if any)
        await db_session.flush()
