from uuid import UUID

from pydantic import BaseModel, Field, RootModel
from typing import Dict, Any, Optional, Tuple

# TODO: omit none fields 

# Job creation schemas

class BillType(BaseModel):
    """Determined type and confidence of a bill"""
    name: str = Field(description="Type name e.g. 'electric', 'water', etc.")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score between 0 and 1")

class JobBillInfo(BaseModel):
    """Bill information with type and confidence"""
    pages: tuple[int, int] = Field(description="Page split for the bill, as a tuple of (start_page, end_page)")
    bill_type: BillType = Field()

class ClassifyPdfResponse(BaseModel):
    """Response for a single PDF classification result"""
    error: bool = Field(default=False)
    error_message: str = Field(default="")
    retryable: bool = Field(default=False)
    info: Dict[UUID, JobBillInfo] = Field(default_factory=dict, description="Map of Bill_ID -> BillInfo, only present when error=False")

class JobResponse(BaseModel):
    """Response for creating a job"""
    data: Dict[UUID, ClassifyPdfResponse] = Field(description="Map of Image_ID -> ClassifyPdfResponse")
    job_id: Optional[UUID] = Field(default=None, description="ID of the created job, if creation was successful")
    error: bool = Field(default=False)
    error_message: str = Field(default="")

# Parse schemas

# TODO: is this fine for the frontend?
class ParseBillsRequest(BaseModel):
    """Request to parse pdfs from a job"""
    image_id: UUID = Field(description="ID of the image")
    bill_ids: list[UUID] = Field(description="IDs of parsed bills to process")

class ParsedBillData(BaseModel):
    """Parsed data from a single bill"""
    error: bool = Field(default=False)
    error_message: str = Field(default="")
    retryable: bool = Field(default=False)
    bill_type: Optional[str] = Field(default=None, description="e.g. 'electric', 'water', etc.")
    page_splits: Optional[Tuple[int, int]] = Field(default=None, description="Page splits for the bill, as a tuple of (start_page, end_page)")
    parsed_bill: Dict[str, Any] = Field(default_factory=dict)

class ParsePdfResult(BaseModel):
    """Response containing parsed bill data and errors (if any)"""
    error: bool = Field(default=False)
    error_message: str = Field(default="")
    retryable: bool = Field(default=False)
    bills: Dict[UUID, ParsedBillData] = Field(default_factory=dict)

class ParseBillsResponse(BaseModel):
    """Response containing parsed bill data and errors (if any)"""
    data: Dict[UUID, ParsePdfResult] = Field(default_factory=dict, description="Map of image_id -> Bill_id -> ParsedBillData")

# Bill schemas

class ConfirmedBillInfo(BaseModel):
    """Information about a bill to be confirmed"""
    bill_id: UUID = Field()
    pages: tuple[int, int] = Field(description="Confirmed page split for the bill, as a tuple of (start_page, end_page)")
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
    # TODO: change to reflect current pattern
    data: Dict[str, Dict[str, FinalParsedBillData]] = Field(description="Map of filename -> Bill_ID -> ParsedBillData ")
