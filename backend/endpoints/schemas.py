from pydantic import BaseModel, RootModel
from typing import Dict, Any

class ProcessPdfResponse(BaseModel):
    error: bool 
    data: Dict[str, Any] | str # contains each found bill split and type

class ProcessJobResponse(RootModel[Dict[str, ProcessPdfResponse]]):
    pass

class ParsedBillData(BaseModel):
    error: bool
    retryable: bool
    parsed_bill: Dict[str, Any] | str

class ParseBillResponse(BaseModel):
    data: Dict[str, Dict[str, ParsedBillData]]  # file name -> bill id -> parsed data
