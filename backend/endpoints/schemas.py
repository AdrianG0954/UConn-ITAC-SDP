from uuid import UUID

from pydantic import BaseModel, Field, RootModel, model_validator
from typing import Dict, Any, Optional, Tuple
from enum import StrEnum
from backend.db_models.jobs import JobStatusEnum
from datetime import datetime
from fastapi.responses import StreamingResponse

# Job creation schemas

class BillType(BaseModel):
    """Determined type and confidence of a bill"""
    name: str = Field(description="Type name e.g. 'electric', 'water', etc.")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score between 0 and 1")

class JobBillInfo(BaseModel):
    """Bill information with type and confidence"""
    split: tuple[int, int] = Field(description="Page split for the bill, as a tuple of (start_page, end_page)")
    bill_type: BillType = Field()

class ClassifyPdfResponse(BaseModel):
    """Response for a single PDF classification result"""
    error: bool = Field(default=False)
    error_message: str = Field(default="")
    retryable: bool = Field(default=False)
    info: Dict[str, JobBillInfo] = Field(default_factory=dict, description="Map of Bill_ID -> BillInfo, only present when error=False")

class JobResponse(BaseModel):
    """Response for creating a job"""
    data: Dict[str, ClassifyPdfResponse] = Field(description="Map of filename -> ClassifyPdfResponse")
    job_id: Optional[UUID] = Field(default=None, description="ID of the created job, if creation was successful")
    error: bool = Field(default=False)
    error_message: str = Field(default="")

# Parse schemas

# TODO: is this fine for the frontend?
class ParseBillsRequest(BaseModel):
    """Request to parse pdfs from a job"""
    image_id: UUID = Field(description="ID of the image")
    parsed_bill_ids: list[UUID] = Field(description="IDs of parsed bills to process")

class ParsedBillData(BaseModel):
    """Parsed data from a single bill"""
    error: bool = Field(default=False)
    error_message: str = Field(default="")
    retryable: bool = Field(default=False)
    bill_type: Optional[str] = Field(default=None, description="e.g. 'electric', 'water', etc.")
    bill_splits: Optional[Tuple[int, int]] = Field(default=None, description="Page splits for the bill, as a tuple of (start_page, end_page)")
    parsed_bill: Dict[str, Any] = Field(default_factory=dict)

class ParsePdfResult(BaseModel):
    """Response containing parsed bill data and errors (if any)"""
    error: bool = Field(default=False)
    error_message: str = Field(default="")
    retryable: bool = Field(default=False)
    bills: Dict[str, ParsedBillData] = Field(default_factory=dict)

class ParseBillsResponse(BaseModel):
    """Response containing parsed bill data and errors (if any)"""
    data: Dict[str, ParsePdfResult] = Field(default_factory=dict, description="Map of pdfilename -> Bill_ID -> ParsedBillData")

# Bill schemas

class ConfirmedBillInfo(BaseModel):
    """Information about a bill to be confirmed"""
    bill_id: UUID = Field()
    split: tuple[int, int] = Field(description="Confirmed page split for the bill, as a tuple of (start_page, end_page)")
    bill_type: str = Field(description="e.g. 'electric', 'water', etc.")

# Filtering schemas
class FilterBillRequest(RootModel[Dict[str, Dict[str, ParsedBillData]]]):
    """Allows no key to be present in the request"""
    pass

class FinalParsedBillData(BaseModel):
    """ Contain only important details from bill """
    bill_type: str = Field(description="e.g. 'electric', 'water', etc.")
    parsed_bill: Dict[str, Any] = Field(default_factory=dict)

class FilterBillResponse(BaseModel):
    """ Response containing filtered parsed bill data"""
    data: Dict[str, Dict[str, FinalParsedBillData]]  # Map of filename -> Bill_ID -> FinalParsedBillData 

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
    updated_at: datetime

# GET /bills response schema
class GetBillsID(BaseModel):
    bill_id: UUID

class GetBillsResponse(BaseModel):
    bills: dict[UUID, list[GetBillsID]]

# GET /bill response schema
class GetBillResponse(BaseModel):
    page_start: int 
    page_end: int 
    error_message: str 
    parsed_bill: dict 

