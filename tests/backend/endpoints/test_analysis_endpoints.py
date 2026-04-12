"""HTTP tests for job analysis routes (DB dependency overridden; repo/service mocked)."""
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from backend.endpoints.core_logic import app
from backend.endpoints.schemas import JobAnalysisResponse, JobAnalysisResponseHelper
from backend.endpoints.server import request_db_session
from backend.models.bill_keywords import UtilityType
from backend.db_models.users import Users, RoleEnum
from backend.services.user_service import get_current_user


JOB_ID = UUID("00000000-0000-0000-0000-000000000001")


@pytest.fixture
def client():
    async def _fake_db():
        yield MagicMock()

    app.dependency_overrides[get_current_user] = lambda: Users(
        id=uuid4(),
        email="test@example.com",
        first_name="John",
        last_name="Doe",
        role=RoleEnum.USER,
        password_hash="$2b$12$VZzeDyPwA2YGcJEH01o5ZuNUXlRUWSaGQ1SwzgRAhtRv.YjqBA6eW"
    )
    app.dependency_overrides[request_db_session] = _fake_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(request_db_session, None)


def test_get_job_analysis_empty(client):
    with patch("backend.endpoints.core_logic.AnalysisRepository") as MockRepo:
        instance = MockRepo.return_value
        instance.get_analysis_by_job = AsyncMock(return_value=[])

        r = client.get(f"/jobs/{JOB_ID}/analysis")

    assert r.status_code == 200
    assert r.json() == {"data": {}}


def test_get_job_analysis_with_rows(client):
    row = MagicMock()
    row.utility_type = UtilityType.ELECTRICITY
    row.result = {"summary": {"Total_kWh": 500.0}, "monthly_rows": []}

    with patch("backend.endpoints.core_logic.AnalysisRepository") as MockRepo:
        instance = MockRepo.return_value
        instance.get_analysis_by_job = AsyncMock(return_value=[row])

        r = client.get(f"/jobs/{JOB_ID}/analysis")

    assert r.status_code == 200
    assert r.json() == {
        "data": {"electricity": {"summary": {"Total_kWh": 500.0}, "monthly_rows": []}}
    }


def test_post_run_job_analysis(client):
    mock_run = AsyncMock(
        return_value=JobAnalysisResponse(
            data={
                "electricity": JobAnalysisResponseHelper(
                    summary={"Total_kWh": 1.0, "Total_kW": 2.0},
                    monthly_rows=[],
                )
            }
        )
    )
    with patch("backend.endpoints.core_logic.AnalysisService") as MockSvc:
        MockSvc.return_value.run = mock_run
        r = client.post(f"/jobs/{JOB_ID}/analysis/run", json=[str(JOB_ID)])

    assert r.status_code == 200
    assert r.json()["data"]["electricity"]["summary"]["Total_kWh"] == 1.0
    mock_run.assert_awaited_once()
