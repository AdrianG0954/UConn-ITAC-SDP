from typing import List
from uuid import UUID, uuid4

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_models.analysis import Analysis
from backend.models.bill_keywords import UtilityType


class AnalysisRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create_analysis(
        self,
        job_id: UUID,
        utility_type: UtilityType,
        result: dict,
    ) -> UUID:
        """
        Persist a new analysis result for a job / utility type pair.

        Returns: The ID of the newly created Analysis row.
        """
        analysis_id = uuid4()
        row = Analysis(
            id=analysis_id,
            job_id=job_id,
            utility_type=utility_type,
            result=result,
        )
        self.db_session.add(row)
        return analysis_id

    async def delete_analysis_for_job(self, job_id: UUID) -> None:
        """Remove all analysis rows for a job (e.g. before re-running aggregation)."""
        stmt = delete(Analysis).where(Analysis.job_id == job_id)
        await self.db_session.execute(stmt)

    async def get_analysis_by_job(self, job_id: UUID) -> List[Analysis]:
        """Return all Analysis rows for a given job."""
        stmt = select(Analysis).where(Analysis.job_id == job_id)
        result = await self.db_session.execute(stmt)
        return list(result.scalars().all())
