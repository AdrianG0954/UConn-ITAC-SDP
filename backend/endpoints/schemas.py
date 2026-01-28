from pydantic import BaseModel, RootModel
from typing import Dict, Any

class ProcessPdfResponse(BaseModel):
    error: bool 
    data: Dict[str, Any] | str

class ProcessJobResponse(RootModel[Dict[str, ProcessPdfResponse]]):
    pass

class ParsedBillData(BaseModel):
    error: bool
    bill_type : str
    retryable: bool
    parsed_bill: Dict[str, Any] | str

class ParseBillResponse(BaseModel):
    data: Dict[str,Dict[str, Dict[str, ParsedBillData]]] 

