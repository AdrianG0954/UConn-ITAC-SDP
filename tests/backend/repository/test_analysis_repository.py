"""Tests for AnalysisRepository."""
import pytest

from backend.repository.analysis_repository import AnalysisRepository
from backend.models.bill_keywords import UtilityType
from tests.backend.conftest import TEST_JOB


@pytest.mark.asyncio
async def test_create_and_get_by_job(db_session):
    repo = AnalysisRepository(db_session)
    payload = {"Total_kWh": 123.4, "Supply_Rate_per_kWh": 0.05}

    aid = await repo.create_analysis(
        job_id=TEST_JOB,
        utility_type=UtilityType.ELECTRICITY,
        result=payload,
    )
    await db_session.flush()

    assert aid is not None
    rows = await repo.get_analysis_by_job(TEST_JOB)
    assert len(rows) == 1
    assert rows[0].id == aid
    assert rows[0].utility_type == UtilityType.ELECTRICITY
    assert rows[0].result == payload
    assert rows[0].result["Total_kWh"] == pytest.approx(123.4)


@pytest.mark.asyncio
async def test_delete_analysis_for_job(db_session):
    repo = AnalysisRepository(db_session)
    await repo.create_analysis(
        job_id=TEST_JOB,
        utility_type=UtilityType.ELECTRICITY,
        result={"a": 1},
    )
    await repo.create_analysis(
        job_id=TEST_JOB,
        utility_type=UtilityType.WATER,
        result={"b": 2},
    )
    await db_session.flush()
    assert len(await repo.get_analysis_by_job(TEST_JOB)) == 2

    await repo.delete_analysis_for_job(TEST_JOB)
    await db_session.flush()

    assert await repo.get_analysis_by_job(TEST_JOB) == []
