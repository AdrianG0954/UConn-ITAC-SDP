from uuid import UUID

from pydantic import BaseModel, Field, RootModel, model_validator
from typing import Dict, Any, Optional, Tuple, List
from enum import StrEnum
from backend.db_models.jobs import JobStatusEnum
from backend.db_models.bills import BillStatusEnum
from backend.models.bill_keywords import UtilityType
from datetime import datetime

# Job creation schemas

class BillType(BaseModel):
    """Determined type and confidence of a bill"""
    name: str = Field(description="Type name e.g. 'electric', 'water', etc.")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score between 0 and 1")

class JobBillInfo(BaseModel):
    """Bill information with type and confidence"""
    pages: Tuple[int, int] = Field(description="Page split for the bill, as a tuple of (start_page, end_page)")
    bill_type: BillType = Field()

class ClassifyPdfResponse(BaseModel):
    """Response for a single PDF classification result"""
    error: bool = Field(default=False)
    error_message: Optional[str] = Field(default=None)
    info: Dict[UUID, JobBillInfo] = Field(default_factory=dict, description="Map of Bill_ID -> BillInfo")

class JobResponse(BaseModel):
    """Response for creating a job"""
    data: Dict[UUID, ClassifyPdfResponse] = Field(description="Map of Image_ID -> ClassifyPdfResponse")
    job_id: Optional[UUID] = Field(default=None, description="ID of the created job, if creation was successful")
    error: bool = Field(default=False)
    error_message: Optional[str] = Field(default=None)

class RetryJobResponse(BaseModel):
    """Response for retrying a job"""
    data: Dict[UUID, ClassifyPdfResponse] = Field(description="Map of Image_ID -> ClassifyPdfResponse for retried images")
    error: bool = Field(default=False)
    error_message: Optional[str] = Field(default=None)

# Parse schemas

class ParseBillsRequest(BaseModel):
    """Request to parse pdfs from a job"""
    image_id: UUID = Field(description="ID of the image")
    bill_ids: List[UUID] = Field(description="IDs of parsed bills to process")

class ParsedBillData(BaseModel):
    """Parsed data from a single bill"""
    error: bool = Field(default=False)
    error_message: Optional[str] = Field(default=None)
    bill_type: Optional[str] = Field(default=None, description="e.g. 'electric', 'water', etc.")
    page_splits: Optional[Tuple[int, int]] = Field(default=None, description="Page splits for the bill, as a tuple of (start_page, end_page)")
    parsed_bill: Dict[str, Any] = Field(default_factory=dict)

class ParsePdfResult(BaseModel):
    """Response containing parsed bill data and errors (if any)"""
    error: bool = Field(default=False)
    error_message: Optional[str] = Field(default=None)
    bills: Dict[UUID, ParsedBillData] = Field(default_factory=dict)

class ParseBillsResponse(BaseModel):
    """Response containing parsed bill data and errors (if any)"""
    job_id: Optional[UUID] = Field(default=None, description="ID of the job")
    data: Dict[UUID, ParsePdfResult] = Field(default_factory=dict, description="Map of image_id -> Bill_id -> ParsedBillData")

# Bill schemas

class ConfirmClassifiedBillRequest(BaseModel):
    """Information about a bill to be confirmed"""
    bill_id: UUID = Field()
    pages: Tuple[int, int] = Field(description="Confirmed page split for the bill, as a tuple of (start_page, end_page)")
    bill_type: str = Field(description="e.g. 'electric', 'water', etc.")

class ConfirmParsedBillRequest(BaseModel):
    """Information about a parsed bill to be confirmed"""
    bill_id: UUID = Field()
    parsed_bill: Dict = Field(description="Confirmed parsed bill data")

class AddBillRequest(BaseModel):
    """Request containing bill info to be added into the Bills table """
    job_id: UUID = Field(description="ID of job")
    image_id: UUID = Field(description="ID of image")
    bill_type_enum: UtilityType = Field(description="Bill type")
    page_start: int = Field(description="The page where the specific bill starts in the pdf")
    page_end: int = Field(description="The page where the specific bill ends in the pdf")

# Filtering schemas
class FilterBillRequest(RootModel[Dict[UUID, ParsePdfResult]]):
    """Allows no key to be present in the request"""
    pass

class FinalParsedBillData(BaseModel):
    """ Contain only important details from bill """
    bill_type: str = Field(description="e.g. 'electric', 'water', etc.")
    page_splits: Optional[Tuple[int, int]] = Field(default=None, description="Page splits for the bill, as a tuple of (start_page, end_page)")
    parsed_bill: Dict[str, Any] = Field(default_factory=dict)

class FilterBillResponse(BaseModel):
    """ Response containing filtered parsed bill data"""
    data: Dict[UUID, Dict[UUID, FinalParsedBillData]] = Field(default_factory=dict, description="Map of Image_ID -> Bill_ID ->FinalParsedBillData")

# get_jobs Query params schema
class SortDirection(StrEnum):
    """ Possible values for SortDirection query parameter"""
    ASC = "ASC"
    DESC = "DESC"

class SortByOptions(StrEnum):
    """ Possible values for SortByOptions query parameter"""
    year = "year"
    job_name = "name"
    company_code = "company_code"
    created_at = "created_at"
    updated_at = "updated_at"

class GetJobsQueryParams(BaseModel):
    filter_status: JobStatusEnum | None = Field(default=None, description="Query parameter to access status column of jobs table that is either classifying, awaiting" \
    "confirmation, complete, or failed")
    sort_by: SortByOptions | None = Field(default=None, description = "Query parameter to sort return jobs which can either be year, company_code," \
    "created_at, or updated_at") 
    sort_direction: SortDirection | None = Field(default=None, description="Query paremeter to specify sort direction which is either ASC or DESC")

    @model_validator(mode='after')
    def check_sort_by_and_sort_direction_are_given_together(self):
        """ Make sure when sort_by query paramter is provided, sort_direction is also provided """
        if (self.sort_by is None and self.sort_direction is not None) or (self.sort_by is not None and self.sort_direction is None):
            raise ValueError("When sorting by a column, sort direction needs to be specified")
        return self 
    
# get_jobs Response  schema
class GetJobsResponse(BaseModel):
    """ Reponse containg information for each job from jobs table"""
    job_id: UUID = Field(description="ID of job")
    name: str = Field(description="Name of job")
    year: int = Field(description="Year all bills will belong to")
    company_code: str = Field(description="Code to distinguish company")
    status: JobStatusEnum = Field(description="Status of job")
    created_at: datetime = Field(description="Datetime the job was created")
    updated_at: datetime = Field(description="Datetime the job was updated")

# get_bills response schema
class GetBillsResponse(BaseModel):
    """ Response containing mapping of bill_ids to image_id """
    data: Dict[UUID, List[UUID]] = Field(default_factory=dict, description="image_ID->[bill-ID]")

# get_bill response schema
class GetBillResponse(BaseModel):
    """ Response containing information from bills table for a specific bill """
    page_start: int = Field(description="Pdf page number where bill starts")
    page_end: int = Field(description="pdf page number where bill ends")
    error_message: str = Field(default="", description="Error message if there is one")
    status: BillStatusEnum = Field(description="Status of bill")
    bill_type: UtilityType = Field(description = "Type of bill")
    parsed_bill: Dict = Field(default_factory=dict, description="Dictionary containing parsed bill info")
