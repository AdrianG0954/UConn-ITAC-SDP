from collections import defaultdict
from typing import Dict, List
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_models.bills import Bills, BillStatusEnum
from backend.models.bill_keywords import UtilityType
from backend.repository.analysis_repository import AnalysisRepository
from backend.repository.bills_repository import BillsRepository
from backend.endpoints.schemas import JobAnalysisResponse, JobAnalysisResponseHelper
from backend.db_models.jobs import JobStatusEnum
from backend.services.helpers import update_job

from backend.utility_analysis import (
    ElectricityAnalysis,
    GasAnalysis,
    WaterAnalysis,
    split_json_fields,
)

# Map each UtilityType to the class that knows how to summarise it.
# FUEL uses the same summary/monthly_rows as GAS (GasAnalysis).
_ANALYSER_MAP = {
    UtilityType.ELECTRICITY: ElectricityAnalysis,
    UtilityType.GAS: GasAnalysis,
    UtilityType.FUEL: GasAnalysis,
    UtilityType.WATER: WaterAnalysis,
}

class AnalysisService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def run(self, job_id: UUID, user_id: UUID, bill_ids: list[UUID] | None = None) -> JobAnalysisResponse:
        """
        Compute and persist analysis results for every utility type present in
        the confirmed bills of *job_id*.

        Returns a dict of
        { utility_type_value -> {"summary": summary_dict, "monthly_rows": [...] } }.
        """
        bills = await self._fetch_confirmed_bills(job_id, user_id, bill_ids)
        if not bills:
            return JobAnalysisResponse(data={})

        grouped = self._group_by_utility(bills)
        results: Dict[str, JobAnalysisResponseHelper] = {}

        analysis_repo = AnalysisRepository(self.db_session)
        await analysis_repo.delete_analysis_for_job(job_id)

        for utility_type, bills_json in grouped.items():
            analyser = _ANALYSER_MAP.get(utility_type)
            if analyser is None:
                # Unknown utility type — skip rather than crash the whole job.
                continue

            try:
                aggregated = split_json_fields(bills_json)
                summary = analyser.summary(aggregated)
                monthly_rows = analyser.monthly_rows(bills_json)
            except Exception as e:
                # TODO: proper logging
                print(f"[AnalysisService] Failed to analyse {utility_type} for job {job_id}: {e}")
                continue

            await analysis_repo.create_analysis(
                job_id=job_id,
                utility_type=utility_type,
                result={
                    "summary": summary,
                    "monthly_rows": monthly_rows,
                },
            )

            results[utility_type.value] = JobAnalysisResponseHelper(
                summary=summary,
                monthly_rows=monthly_rows)
            

        await update_job(self.db_session, job_id=job_id, user_id=user_id, status=JobStatusEnum.ANALYZED)
        return JobAnalysisResponse(data=results)

    async def _fetch_confirmed_bills(
        self, job_id: UUID, user_id: UUID, bill_ids: List[UUID] | None
    ) -> List[Bills]:
        """Return all CONFIRMED bills for the given job that have parsed data."""
        bills_repo = BillsRepository(self.db_session)
        all_bills = (
            await bills_repo.get_bills(user_id, job_id, bill_ids)
            if bill_ids
            else await bills_repo.get_all_bills(user_id, job_id)
        )
        return [
            b for b in all_bills
            if b.status == BillStatusEnum.CONFIRMED and b.parsed_bill
        ]

    @staticmethod
    def _group_by_utility(bills: List[Bills]) -> Dict[UtilityType, List[dict]]:
        """
        Group parsed_bill payloads by their utility type.

        Returns: { UtilityType -> [parsed_bill dict, ...] }
        """
        grouped: Dict[UtilityType, List[dict]] = defaultdict(list)
        for bill in bills:
            if bill.bill_type_enum is not None:
                grouped[bill.bill_type_enum].append(bill.parsed_bill)
        return grouped
