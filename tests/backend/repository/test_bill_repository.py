"""Tests for Bill Repository"""
import pytest
import pytest_asyncio

from backend.repository.bills_repository import BillsRepository
from backend.repository.image_repository import ImageObjectsRepository
from backend.models.bill_keywords import UtilityType
from backend.db_models.bills import BillStatusEnum
from tests.backend.conftest import TEST_USER, TEST_JOB, NON_EXISTING_ID


@pytest_asyncio.fixture(scope="function")
async def create_image_object(db_session):
    """Create a test image object."""
    imageRepo = ImageObjectsRepository(db_session)
    image_id = await imageRepo.create_image_object(
        job_id=TEST_JOB,
        pdf_name="test.pdf",
        size_bytes=1024,
        uploaded_by=TEST_USER,
        object_key="test_object_key"
    )
    await db_session.flush()
    return image_id


@pytest.mark.asyncio
async def test_create_bill(db_session, create_image_object):
    """Test bill creation with valid and invalid users"""
    repo = BillsRepository(db_session)
    image_id = create_image_object

    # Test bill creation
    bill_id = await repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.CLASSIFYING
    )
    assert bill_id is not None
    
    bill = await repo.get_bill(bill_id)
    assert bill is not None
    assert bill.id == bill_id
    assert bill.job_id == TEST_JOB
    assert bill.image_id == image_id
    assert bill.status == BillStatusEnum.CLASSIFYING

    # Test non-existent bill creation
    with pytest.raises(Exception):
        bill_id = await repo.create_bill(
            job_id=NON_EXISTING_ID,
            image_id=NON_EXISTING_ID,
            status=BillStatusEnum.CLASSIFYING
        )
        # flush to raise exception (if any)
        await db_session.flush()


@pytest.mark.asyncio
async def test_get_bill(db_session, create_image_object):
    """Test get bill(s) functions"""
    repo = BillsRepository(db_session)
    image_id = create_image_object

    # Create multiple bills to retrieve
    bill_id1 = await repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.COMPLETE
    )
    bill_id2 = await repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.COMPLETE
    )

   # Test getting multiple bills
    bills = await repo.get_bills(job_id=TEST_JOB, bill_ids=[bill_id1, bill_id2])
    assert len(bills) == 2
    assert all(bill.job_id == TEST_JOB for bill in bills)
    assert all(bill.image_id == image_id for bill in bills)
    assert all(bill.status == BillStatusEnum.COMPLETE for bill in bills)

    # Test getting a specific bill
    bill = await repo.get_bill(bill_id1)
    assert bill is not None
    assert bill.id == bill_id1
    assert bill.job_id == TEST_JOB
    assert bill.image_id == image_id
    assert bill.status == BillStatusEnum.COMPLETE

    # Test getting a non-existent bill
    bill = await repo.get_bill(NON_EXISTING_ID)
    assert bill is None

    # Test getting bills with missing bill_ids (should raise ValueError)
    with pytest.raises(ValueError):
        await repo.get_bills(job_id=TEST_JOB, bill_ids=[bill_id1, NON_EXISTING_ID])


@pytest.mark.asyncio
async def test_update_bill(db_session, create_image_object):
    """Test updating bill(s)"""
    repo = BillsRepository(db_session)
    image_id = create_image_object

    # Create bill to be updated
    bill_id = await repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.CLASSIFYING
    )
    await db_session.flush()

    # Test updating the bill
    res = await repo.update_bill(
        bill_id=bill_id,
        status=BillStatusEnum.COMPLETE
    )
    assert res is not None
    bill = await repo.get_bill(bill_id)
    assert bill is not None
    assert bill.status == BillStatusEnum.COMPLETE

    # Test updating the bill with a non-existent ID
    res = await repo.update_bill(
        bill_id=NON_EXISTING_ID,
        status=BillStatusEnum.COMPLETE
    )
    assert res is None


@pytest.mark.asyncio
async def test_get_bills_ordering(db_session, create_image_object):
    """Test that get_bills returns results ordered by page_start and page_end"""
    repo = BillsRepository(db_session)
    image_id = create_image_object

    # Create bills in non-sequential order
    bill_id3 = await repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.CLASSIFYING,
        page_start=5,
        page_end=10
    )
    bill_id1 = await repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.CLASSIFYING,
        page_start=0,
        page_end=2
    )
    bill_id2 = await repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.CLASSIFYING,
        page_start=2,
        page_end=5
    )
    await db_session.flush()

    # Get bills and verify they are ordered by page_start, then page_end
    bills = await repo.get_bills(job_id=TEST_JOB, bill_ids=[bill_id3, bill_id1, bill_id2])
    assert len(bills) == 3
    assert bills[0].id == bill_id1
    assert bills[0].page_start == 0
    assert bills[0].page_end == 2
    assert bills[1].id == bill_id2
    assert bills[1].page_start == 2
    assert bills[1].page_end == 5
    assert bills[2].id == bill_id3
    assert bills[2].page_start == 5
    assert bills[2].page_end == 10


@pytest.mark.asyncio
async def test_confirm_bills(db_session, create_image_object):
    """Test confirming bill(s)"""
    repo = BillsRepository(db_session)
    image_id = create_image_object

    # Create bill(s) to be confirmed
    bill_id1 = await repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.CLASSIFYING,
        page_start=0,
        page_end=1
    )
    bill_id2 = await repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.CLASSIFYING,
        page_start=1,
        page_end=2
    )
    await db_session.flush()

    # Test confirming the bill
    confirmations = [
        {"bill_id": bill_id1, "page_start": 0, "page_end": 1, "bill_type_enum": UtilityType.ELECTRICITY, "status": BillStatusEnum.CONFIRMED},
        {"bill_id": bill_id2, "page_start": 1, "page_end": 2, "bill_type_enum": UtilityType.WATER, "status": BillStatusEnum.CONFIRMED}
    ]
    await repo.confirm_bills(job_id=TEST_JOB, confirmations=confirmations)

    bill1 = await repo.get_bill(bill_id1)
    assert bill1 is not None
    assert bill1.status == BillStatusEnum.CONFIRMED

    bill2 = await repo.get_bill(bill_id2)
    assert bill2 is not None
    assert bill2.status == BillStatusEnum.CONFIRMED

    # Test confirming bills is idempotent (confirming same bills again should work)
    await repo.confirm_bills(job_id=TEST_JOB, confirmations=confirmations)
    
    bill1_again = await repo.get_bill(bill_id1)
    assert bill1_again is not None
    assert bill1_again.status == BillStatusEnum.CONFIRMED
    
    bill2_again = await repo.get_bill(bill_id2)
    assert bill2_again is not None
    assert bill2_again.status == BillStatusEnum.CONFIRMED


@pytest.mark.asyncio
async def test_confirm_bills_with_parsed_data(db_session, create_image_object):
    """Test confirming bill(s) with parsed_bill data"""
    repo = BillsRepository(db_session)
    image_id = create_image_object

    # Create bills to be confirmed with parsed data
    bill_id1 = await repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.AWAITING_CONFIRMATION,
        bill_type_enum=UtilityType.ELECTRICITY
    )
    bill_id2 = await repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.AWAITING_CONFIRMATION,
        bill_type_enum=UtilityType.WATER
    )
    await db_session.flush()

    # Test confirming with parsed_bill data
    parsed_data_1 = {"total_charges": 100.50, "account_number": "12345"}
    parsed_data_2 = {"total_charges": 200.75, "account_number": "67890"}
    
    confirmations = [
        {"bill_id": bill_id1, "parsed_bill": parsed_data_1, "status": BillStatusEnum.CONFIRMED},
        {"bill_id": bill_id2, "parsed_bill": parsed_data_2, "status": BillStatusEnum.CONFIRMED}
    ]
    await repo.confirm_bills(job_id=TEST_JOB, confirmations=confirmations)

    bill1 = await repo.get_bill(bill_id1)
    assert bill1 is not None
    assert bill1.status == BillStatusEnum.CONFIRMED
    assert bill1.parsed_bill == parsed_data_1

    bill2 = await repo.get_bill(bill_id2)
    assert bill2 is not None
    assert bill2.status == BillStatusEnum.CONFIRMED
    assert bill2.parsed_bill == parsed_data_2


@pytest.mark.asyncio
async def test_confirm_bills_wrong_job_id(db_session, create_image_object):
    """Test that bills from a different job cannot be confirmed"""
    repo = BillsRepository(db_session)
    image_id = create_image_object
    
    from uuid import uuid4
    different_job_id = uuid4()

    # Create a bill for TEST_JOB
    bill_id = await repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.CLASSIFYING
    )
    await db_session.flush()

    # Try to confirm it with a different job_id (should not update)
    confirmations = [
        {"bill_id": bill_id, "status": BillStatusEnum.CONFIRMED}
    ]
    await repo.confirm_bills(job_id=different_job_id, confirmations=confirmations)
    await db_session.flush()

    # Verify the bill was NOT updated (still CLASSIFYING)
    bill = await repo.get_bill(bill_id)
    assert bill is not None
    assert bill.status == BillStatusEnum.CLASSIFYING  # Should NOT be CONFIRMED


@pytest.mark.asyncio
async def test_delete_bill(db_session, create_image_object):
    """Test deleting bill(s)"""
    repo = BillsRepository(db_session)
    image_id = create_image_object

    # Create a bill to delete
    bill_id = await repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.CLASSIFYING
    )
    await db_session.flush()

    # Verify bill exists
    bill = await repo.get_bill(bill_id)
    assert bill is not None

    # Delete the bill
    await repo.delete_bill(bill_id)

    # Verify bill is deleted
    deleted_bill = await repo.get_bill(bill_id)
    assert deleted_bill is None

    # Test deleting a non-existing bill (should not raise exception)
    await repo.delete_bill(NON_EXISTING_ID)
    assert True  # If we reach this point without exception, the test passes
