from pydantic import BaseModel, RootModel
from typing import Dict, Any

# Shared schemas

class BillType(BaseModel):
    """Bill type with classification confidence (used in responses)"""
    name: str
    confidence: float

# Job creation schemas

class BillInfo(BaseModel):
    """Bill information with type and confidence (used in classification responses)"""
    split: tuple[int, int]
    bill_type: BillType


class ClassifyPdfResponse(BaseModel):
    """Response for a single PDF classification result"""
    error: bool
    error_message: str | None = None  # Only present when error=True
    info: Dict[str, BillInfo] | None = None  # Map of Bill_ID -> BillInfo, only present when error=False


class JobResponse(BaseModel):
    """Response for a job containing multiple PDF classification results"""
    data: Dict[str, ClassifyPdfResponse]  # Map of filename -> ClassifyPdfResponse


# Bill parsing schemas

class BillInfoRequest(BaseModel):
    """Bill information for parsing request (simpler, no confidence)"""
    split: tuple[int, int]
    bill_type: str

class ParsedBillRequest(RootModel[Dict[str, Dict[str, BillInfoRequest]]]):
    """Allows no key to be present in the request"""
    pass

class ParsedBillData(BaseModel):
    """Parsed data from a single bill"""
    error: bool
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
