from pydantic import BaseModel, RootModel, model_validator
from typing import Dict, Any
from uuid import UUID
from enum import StrEnum
from backend.db_models.jobs import JobStatusEnum
from backend.db_models.parsed_bills import BillStatusEnum
from datetime import datetime

# Job creation schemas

class BillType(BaseModel):
    """Bill type with classification confidence"""
    name: str
    confidence: float

class BillInfo(BaseModel):
    """Bill information with type and confidence"""
    split: tuple[int, int]
    bill_type: BillType

class ClassifyPdfResponse(BaseModel):
    """Response for a single PDF classification result"""
    error: bool = False
    error_message: str = ""
    retryable: bool = False
    info: Dict[str, BillInfo] = {}  # Map of Bill_ID -> BillInfo, only present when error=False

class JobResponse(BaseModel):
    """Response for a job"""
    data: Dict[str, ClassifyPdfResponse]  # Map of filename -> ClassifyPdfResponse
    job_id: UUID | None = None
    error: bool = False
    error_message: str = "" 

# Bill parsing schemas

class BillInfoRequest(BaseModel):
    """Bill information for parsing request (simpler, no confidence)"""
    split: tuple[int, int]
    bill_type: str

class ParsedBillRequest(RootModel[Dict[str, Dict[str, BillInfoRequest]]]):
    """RootModel allows no key to be present in the request"""
    pass

class ParsedBillData(BaseModel):
    """Parsed data from a single bill"""
    error: bool = False
    error_message: str | None = None  # Only present when error=True
    retryable: bool
    bill_type: str
    parsed_bill: Dict[str, Any] | None = None  # Structured data, only present when error=False

class ParseBillResponse(BaseModel):
    """Response containing parsed bill data """
    data: Dict[str, Dict[str, ParsedBillData]]  # Map of filename -> Bill_ID -> ParsedBillData  

# Filtering schemas
class FilterBillRequest(RootModel[Dict[str, Dict[str, ParsedBillData]]]):
    """Allows no key to be present in the request"""
    pass

class FinalParsedBillData(BaseModel):
    """ Contain only important details from bill """
    bill_type: str
    parsed_bill: Dict[str, Any] | None = None  # Structured data, only present when error=False

class FilterBillResponse(BaseModel):
    """ Response containing filtered parsed bill data"""
    data: Dict[str, Dict[str, FinalParsedBillData]]  # Map of filename -> Bill_ID -> ParsedBillData 

# /get_jobs Query params schema
class SortDirection(StrEnum):
    ASC = "ASC"
    DESC = "DESC" 

class SortByOptions(StrEnum):
    year = "year"
    company_code = "company_code"
    created_at = "created_at"
    updated_at = "updated_at"

class JobQueryParams(BaseModel):
    filter_status: JobStatusEnum | None = None 
    sort_by: SortByOptions | None = None 
    sort_direction: SortDirection | None = None

    @model_validator(mode='after')
    def check_sort_by_and_sort_direction_are_given_together(self):
        if (self.sort_by is None and self.sort_direction is not None) or (self.sort_by is not None and self.sort_direction is None):
            raise ValueError("When sorting by a column, sort direction needs to be specified")
        return self 
    
class GetJobsResponse(BaseModel):
    job_id: UUID
    year: int
    company_code: str
    status: JobStatusEnum
    created_at: datetime
    updated_at: datetime | None

class GetParsedBillsSummary(BaseModel):
    bill_id: UUID
    bill_status: BillStatusEnum

class GetParsedBillResponse(BaseModel):
    bills: dict[UUID, list[GetParsedBillsSummary]]
