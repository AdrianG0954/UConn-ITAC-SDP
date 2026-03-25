"""
Async integration tests for backend/repository/bills_repository.py
Uses shared db_session from tests.backend.conftest.
Run with: pytest tests/backend/repository/test_bill_repository.py -v
"""

from uuid import uuid4

import pytest
import pytest_asyncio

from backend.db_models.bills import BillStatusEnum
from backend.models.bill_keywords import UtilityType
from backend.repository.bills_repository import BillsRepository
from backend.repository.image_repository import ImageObjectsRepository
from tests.backend.conftest import NON_EXISTING_ID, TEST_JOB, TEST_USER


@pytest_asyncio.fixture(scope="function")
async def create_image_object(db_session):
    """Create a test image object."""
    image_repo = ImageObjectsRepository(db_session)
    image_id = await image_repo.create_image_object(
        job_id=TEST_JOB,
        pdf_name="test.pdf",
        size_bytes=1024,
        uploaded_by=TEST_USER,
        object_key="test_object_key",
    )
    await db_session.flush()
    return image_id


@pytest.mark.asyncio
class TestBillsRepositoryCreate:
    async def test_persists_bill_and_loads_fields(self, db_session, create_image_object):
        repo = BillsRepository(db_session)
        image_id = create_image_object

        bill_id = await repo.create_bill(
            job_id=TEST_JOB,
            image_id=image_id,
            status=BillStatusEnum.CLASSIFYING,
        )
        assert bill_id is not None

        bill = await repo.get_bill(bill_id)
        assert bill is not None
        assert bill.id == bill_id
        assert bill.job_id == TEST_JOB
        assert bill.image_id == image_id
        assert bill.status == BillStatusEnum.CLASSIFYING

    async def test_raises_for_invalid_job_or_image(self, db_session, create_image_object):
        repo = BillsRepository(db_session)
        _ = create_image_object

        with pytest.raises(Exception):
            await repo.create_bill(
                job_id=NON_EXISTING_ID,
                image_id=NON_EXISTING_ID,
                status=BillStatusEnum.CLASSIFYING,
            )
            await db_session.flush()


@pytest.mark.asyncio
class TestBillsRepositoryGet:
    async def test_get_bills_and_get_bill(self, db_session, create_image_object):
        repo = BillsRepository(db_session)
        image_id = create_image_object

        bill_id1 = await repo.create_bill(
            job_id=TEST_JOB,
            image_id=image_id,
            status=BillStatusEnum.COMPLETE,
        )
        bill_id2 = await repo.create_bill(
            job_id=TEST_JOB,
            image_id=image_id,
            status=BillStatusEnum.COMPLETE,
        )

        bills = await repo.get_bills(job_id=TEST_JOB, bill_ids=[bill_id1, bill_id2])
        assert len(bills) == 2
        assert all(bill.job_id == TEST_JOB for bill in bills)
        assert all(bill.image_id == image_id for bill in bills)
        assert all(bill.status == BillStatusEnum.COMPLETE for bill in bills)

        bill = await repo.get_bill(bill_id1)
        assert bill is not None
        assert bill.id == bill_id1
        assert bill.job_id == TEST_JOB
        assert bill.image_id == image_id
        assert bill.status == BillStatusEnum.COMPLETE

        assert await repo.get_bill(NON_EXISTING_ID) is None

        with pytest.raises(ValueError):
            await repo.get_bills(job_id=TEST_JOB, bill_ids=[bill_id1, NON_EXISTING_ID])


@pytest.mark.asyncio
class TestBillsRepositoryUpdate:
    async def test_updates_existing_bill(self, db_session, create_image_object):
        repo = BillsRepository(db_session)
        image_id = create_image_object

        bill_id = await repo.create_bill(
            job_id=TEST_JOB,
            image_id=image_id,
            status=BillStatusEnum.CLASSIFYING,
        )
        await db_session.flush()

        res = await repo.update_bill(
            bill_id=bill_id,
            status=BillStatusEnum.COMPLETE,
        )
        assert res is not None
        bill = await repo.get_bill(bill_id)
        assert bill is not None
        assert bill.status == BillStatusEnum.COMPLETE

    async def test_returns_none_for_missing_bill(self, db_session, create_image_object):
        repo = BillsRepository(db_session)
        _ = create_image_object

        res = await repo.update_bill(
            bill_id=NON_EXISTING_ID,
            status=BillStatusEnum.COMPLETE,
        )
        assert res is None


@pytest.mark.asyncio
class TestBillsRepositoryGetOrdering:
    async def test_get_bills_ordered_by_page_start_then_page_end(self, db_session, create_image_object):
        repo = BillsRepository(db_session)
        image_id = create_image_object

        bill_id3 = await repo.create_bill(
            job_id=TEST_JOB,
            image_id=image_id,
            status=BillStatusEnum.CLASSIFYING,
            page_start=5,
            page_end=10,
        )
        bill_id1 = await repo.create_bill(
            job_id=TEST_JOB,
            image_id=image_id,
            status=BillStatusEnum.CLASSIFYING,
            page_start=0,
            page_end=2,

        )
        bill_id2 = await repo.create_bill(
            job_id=TEST_JOB,
            image_id=image_id,
            status=BillStatusEnum.CLASSIFYING,
            page_start=2,
            page_end=5,
        )
        await db_session.flush()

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
class TestBillsRepositoryConfirm:
    async def test_confirm_classification_idempotent(self, db_session, create_image_object):
        repo = BillsRepository(db_session)
        image_id = create_image_object

        bill_id1 = await repo.create_bill(
            job_id=TEST_JOB,
            image_id=image_id,
            status=BillStatusEnum.CLASSIFYING,
            page_start=0,
            page_end=1,
        )
        bill_id2 = await repo.create_bill(
            job_id=TEST_JOB,
            image_id=image_id,
            status=BillStatusEnum.CLASSIFYING,
            page_start=1,
            page_end=2,
        )
        await db_session.flush()

        confirmations = [
            {
                "bill_id": bill_id1,
                "page_start": 0,
                "page_end": 1,
                "bill_type_enum": UtilityType.ELECTRICITY,
                "status": BillStatusEnum.CONFIRMED,
            },
            {
                "bill_id": bill_id2,
                "page_start": 1,
                "page_end": 2,
                "bill_type_enum": UtilityType.WATER,
                "status": BillStatusEnum.CONFIRMED,
            },
        ]
        await repo.confirm_bills(job_id=TEST_JOB, confirmations=confirmations)

        for bid in (bill_id1, bill_id2):
            bill = await repo.get_bill(bid)
            assert bill is not None
            assert bill.status == BillStatusEnum.CONFIRMED

        await repo.confirm_bills(job_id=TEST_JOB, confirmations=confirmations)

        bill1_again = await repo.get_bill(bill_id1)
        assert bill1_again is not None
        assert bill1_again.status == BillStatusEnum.CONFIRMED

        bill2_again = await repo.get_bill(bill_id2)
        assert bill2_again is not None
        assert bill2_again.status == BillStatusEnum.CONFIRMED


@pytest.mark.asyncio
class TestBillsRepositoryConfirmParsed:
    async def test_stores_parsed_bill_json(self, db_session, create_image_object):
        repo = BillsRepository(db_session)
        image_id = create_image_object

        bill_id1 = await repo.create_bill(
            job_id=TEST_JOB,
            image_id=image_id,
            status=BillStatusEnum.AWAITING_CONFIRMATION,
            bill_type_enum=UtilityType.ELECTRICITY,
        )
        bill_id2 = await repo.create_bill(
            job_id=TEST_JOB,
            image_id=image_id,
            status=BillStatusEnum.AWAITING_CONFIRMATION,
            bill_type_enum=UtilityType.WATER,
        )
        await db_session.flush()

        parsed_data_1 = {"total_charges": 100.50, "account_number": "12345"}
        parsed_data_2 = {"total_charges": 200.75, "account_number": "67890"}

        confirmations = [
            {"bill_id": bill_id1, "parsed_bill": parsed_data_1, "status": BillStatusEnum.CONFIRMED},
            {"bill_id": bill_id2, "parsed_bill": parsed_data_2, "status": BillStatusEnum.CONFIRMED},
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
class TestBillsRepositoryCrossJob:
    async def test_confirm_with_wrong_job_id_does_not_update(self, db_session, create_image_object):
        repo = BillsRepository(db_session)
        image_id = create_image_object
        different_job_id = uuid4()

        bill_id = await repo.create_bill(
            job_id=TEST_JOB,
            image_id=image_id,
            status=BillStatusEnum.CLASSIFYING,
        )
        await db_session.flush()

        confirmations = [{"bill_id": bill_id, "status": BillStatusEnum.CONFIRMED}]
        await repo.confirm_bills(job_id=different_job_id, confirmations=confirmations)
        await db_session.flush()

        bill = await repo.get_bill(bill_id)
        assert bill is not None
        assert bill.status == BillStatusEnum.CLASSIFYING


@pytest.mark.asyncio
class TestBillsRepositoryDelete:
    async def test_deletes_existing_bill(self, db_session, create_image_object):
        repo = BillsRepository(db_session)
        image_id = create_image_object

        bill_id = await repo.create_bill(
            job_id=TEST_JOB,
            image_id=image_id,
            status=BillStatusEnum.CLASSIFYING,
        )
        await db_session.flush()

        assert await repo.get_bill(bill_id) is not None

        await repo.delete_bill(bill_id)

        assert await repo.get_bill(bill_id) is None

    async def test_delete_missing_bill_does_not_raise(self, db_session):
        repo = BillsRepository(db_session)

        await repo.delete_bill(NON_EXISTING_ID)
