"""Tests for AnalysisService (requires pytest-postgresql / libpq)."""
import pytest
import pytest_asyncio

from backend.services.analysis_service import AnalysisService
from backend.repository.analysis_repository import AnalysisRepository
from backend.repository.bills_repository import BillsRepository
from backend.repository.image_repository import ImageObjectsRepository
from backend.models.bill_keywords import UtilityType
from backend.db_models.bills import BillStatusEnum
from tests.backend.conftest import TEST_JOB, TEST_USER

pytestmark = pytest.mark.asyncio

_ELECTRIC_PARSED = {
    "billing_period_end_date": "01/31/2024",
    "monthly_usage": {"total": 100},
    "total_demand_use_kw": 50.0,
    "supply_charges": {"supply": 10.0},
    "delivery_charges": {"kwh": {"del": 5.0}, "kw": {"demand": 3.0}},
    "sales_tax": 1.0,
    "late_fees": 0.0,
    "other_charges": {},
}


@pytest_asyncio.fixture(scope="function")
async def create_image_object(db_session):
    """Create a test image object for analysis service tests."""
    image_repo = ImageObjectsRepository(db_session)
    image_id = await image_repo.create_image_object(
        job_id=TEST_JOB,
        pdf_name="analysis_test.pdf",
        size_bytes=1024,
        uploaded_by=TEST_USER,
        object_key="analysis_test_object_key",
    )
    await db_session.flush()
    return image_id


async def _make_confirmed_electric_bill(db_session, image_id):
    bills_repo = BillsRepository(db_session)
    bill_id = await bills_repo.create_bill(
        job_id=TEST_JOB,
        image_id=image_id,
        status=BillStatusEnum.CONFIRMED,
        bill_type_enum=UtilityType.ELECTRICITY,
        parsed_bill=_ELECTRIC_PARSED,
        user_id=TEST_USER,
    )
    await db_session.flush()
    return bill_id


async def test_run_returns_empty_without_confirmed_parsed_bills(db_session):
    out = await AnalysisService(db_session).run(TEST_JOB, TEST_USER)
    assert out.data == {}


async def test_run_persists_electricity_summary(db_session, create_image_object):
    await _make_confirmed_electric_bill(db_session, create_image_object)
    out = await AnalysisService(db_session).run(TEST_JOB, TEST_USER)
    await db_session.flush()

    assert "electricity" in out.data
    assert out.data["electricity"].summary["Total_kWh"] == 100.0
    assert out.data["electricity"].summary["Total_Delivery_Consumption_Charges"] == 5.0
    assert out.data["electricity"].summary["Total_Consumption_Charges"] == 15.0
    assert out.data["electricity"].summary["Consumption_Rate_per_kWh"] == 0.15
    assert out.data["electricity"].monthly_rows[0]["month"] == "Jan-2024"
    assert out.data["electricity"].monthly_rows[0]["kwh_usage"] == 100.0

    rows = await AnalysisRepository(db_session).get_analysis_by_job(TEST_JOB)
    assert len(rows) == 1
    assert rows[0].utility_type == UtilityType.ELECTRICITY
    assert rows[0].result["summary"]["Total_kWh"] == 100.0
    assert rows[0].result["monthly_rows"][0]["month"] == "Jan-2024"


async def test_run_replaces_previous_rows(db_session, create_image_object):
    await _make_confirmed_electric_bill(db_session, create_image_object)

    await AnalysisService(db_session).run(TEST_JOB, TEST_USER)
    await db_session.flush()
    first_ids = {r.id for r in await AnalysisRepository(db_session).get_analysis_by_job(TEST_JOB)}

    await AnalysisService(db_session).run(TEST_JOB, TEST_USER)
    await db_session.flush()
    second_ids = {r.id for r in await AnalysisRepository(db_session).get_analysis_by_job(TEST_JOB)}

    assert len(second_ids) == 1
    assert first_ids != second_ids


async def test_skips_unknown_utility(db_session, create_image_object):
    bills_repo = BillsRepository(db_session)
    await bills_repo.create_bill(
        job_id=TEST_JOB,
        image_id=create_image_object,
        status=BillStatusEnum.CONFIRMED,
        bill_type_enum=UtilityType.UNKNOWN,
        parsed_bill={"any": 1},
        user_id=TEST_USER,
    )
    await db_session.flush()

    out = await AnalysisService(db_session).run(TEST_JOB, TEST_USER)
    assert out.data == {}
