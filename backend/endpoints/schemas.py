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
    info: Dict[str, BillInfo] | str  # Map of Bill_ID -> BillInfo, or error message string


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
    retryable: bool
    bill_type: str
    parsed_bill: Dict[str, Any] | str  # Structured data or error message


class ParseBillResponse(BaseModel):
    """Response containing parsed bill data """
    data: Dict[str, Dict[str, ParsedBillData]]  # Map of filename -> Bill_ID -> ParsedBillData  
