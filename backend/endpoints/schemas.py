from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, RootModel, model_validator, field_validator
from typing import Dict, Any, Optional, Tuple, List, Literal
from enum import StrEnum

from backend.db_models.jobs import JobStatusEnum
from backend.db_models.bills import BillStatusEnum
from backend.db_models.users import RoleEnum
from backend.models.bill_keywords import UtilityType


class SortDirection(StrEnum):
    """ Possible values for SortDirection query parameter"""
    ASC = "ASC"
    DESC = "DESC"


# User schemas 

class CreateUserRequest(BaseModel):
    """ Represents the post body for creating an account and logging in"""
    email: str = Field(description="The user's email")
    password: str = Field(description="The user's password")
    first_name: str = Field(description="User's fist name")
    last_name: str = Field(description="User's last name")

    @field_validator('email')
    def valid_email(cls, v: str) -> str:
        # simple regex
        import re
        if not re.match(r'^\S+@\S+\.\S+$', v):
            raise ValueError('Invalid email')
        return v

    
class LoginRequest(BaseModel):
    """ Represents the post body for creating an account and logging in"""
    email: str = Field(description="The user's email")
    password: str = Field(description="The user's password")

    @field_validator('email')
    def valid_email(cls, v: str) -> str:
        # simple regex
        import re
        if not re.match(r'^\S+@\S+\.\S+$', v):
            raise ValueError('Invalid email')
        return v


class ForgotPasswordRequest(BaseModel):
    """ Represents the patch body for sending an admin the user's email when they forgot their password """
    email: str = Field(description="The user's email")

    @field_validator('email')
    def valid_email(cls, v: str) -> str:
        # simple regex
        import re
        if not re.match(r'^\S+@\S+\.\S+$', v):
            raise ValueError('Invalid email')
        return v

    
class ResetPasswordRequest(BaseModel):
    """ Represents request containing new passwod the user picked out and token for reset passwod link"""
    new_password: str = Field(description="User's new password")


class TokenResponse(BaseModel):
    """ Represents the JWT response format """
    access_token: str = Field(description="The JWT token")
    token_type: str = Field(description="The token type", default="bearer")


class GetUsersResponse(BaseModel):
    """ Represents the response for getting all users """
    id: UUID = Field(description="The user's ID")
    first_name: str = Field(description="User's fist name")
    last_name: str = Field(description="User's last name")
    role: RoleEnum = Field(description="The user's role")
    is_active: bool = Field(description="Represents if a user's account is activated or not")
    reset_password: bool = Field(description="Represents if user clicked on password reset")


class GetUsersSortByOptions(StrEnum):
    """ Possible values for GetUsersSortByOptions query parameter"""
    first_name = "first_name"
    last_name = "last_name"


class GetUsersQueryParams(BaseModel):
    is_active: Optional[bool] = Field(default=None, description="Filter users by verification status")
    role: Optional[RoleEnum] = Field(default=None, description="Filter users by role")
    reset_password: Optional[bool] = Field(default=None, description="Filter users by password reset request state")
    sort_by: Optional[GetUsersSortByOptions] = Field(default=None, description = "Query parameter to sort returned users by first name or last name") 
    sort_direction: Optional[SortDirection] = Field(default=None, description="Query paremeter to specify sort direction which is either ASC or DESC")

    @model_validator(mode='after')
    def check_sort_by_and_sort_direction_are_given_together(self):
        """ Make sure when sort_by query paramter is provided, sort_direction is also provided """
        if (self.sort_by is None and self.sort_direction is not None) or (self.sort_by is not None and self.sort_direction is None):
            raise ValueError("When sorting by a column, sort direction needs to be specified")
        return self 


class GetUserResponse(BaseModel):
    """ Represents the response for getting the current user """
    first_name: str = Field(description="User's fist name")
    last_name: str = Field(description="User's last name")
    email: str = Field(description="User's email")
    must_change_password: bool = Field(description="Indicator if the user needs to change password")


class UpdateUserProfileRequest(BaseModel):
    """Request Schema for updating user profile"""
    first_name: Optional[str] = Field(description="User's new first name", default=None) 
    last_name: Optional[str] = Field(description="User's new last_name", default=None) 
    email: Optional[str] = Field(description="Users' new email address", default=None) 


class UpdateUserPasswordRequest(BaseModel):
    """ Request Schema for updatind a user's password when he/she did not forget it"""
    current_password: str = Field(description="User's current password")
    new_password: str = Field(description="User's new password")


# Job schemas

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


class UpdateJobRequest(BaseModel):
    """Request schema for updating a job"""
    name: str = Field(description="New job name")


# Parse schemas

class ParseBillsRequest(BaseModel):
    """Request to parse pdfs from a job"""
    image_id: UUID = Field(description="ID of the image")
    bill_ids: List[UUID] = Field(description="IDs of parsed bills to process")
    additional_context: Optional[str] = Field(default=None, description="Additional context to provide to the LLM call")


class ParsedBillValidationSection(BaseModel):
    """Comparison of computed vs expected totals for a section."""
    status: Literal["ok", "warn", "fail", "missing"] = Field(
        description="Whether this section matches the expected value within tolerance.",
    )
    expected: Optional[float] = Field(
        default=None,
        description="Expected subtotal/total extracted from the parsed bill (if present).",
    )
    actual: Optional[float] = Field(
        default=None,
        description="Computed total from summing parsed line items (if possible).",
    )
    confidence: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Per-section confidence score between 0 and 1 (if computable).",
    )


class ParsedBillValidation(BaseModel):
    """Derived validation/confidence based on subtotal/total consistency checks."""
    kind: Literal["electricity", "gas", "water", "fuel", "unknown"] = Field(
        description="Utility kind used for the validation rules.",
    )
    overall_confidence: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Overall confidence score between 0 and 1 (if computable).",
    )
    sections: Dict[str, ParsedBillValidationSection] = Field(
        default_factory=dict,
        description="Map of section key (e.g. supply/delivery/other/total) to comparison data.",
    )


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

class AddBillRequest(BaseModel):
    """
    Request containing bill info to be added into the Bills table
    NOTE: bill_type_confidence is not provided here as this is a user defined bill and not classified by us.
    """
    job_id: UUID = Field(description="ID of job")
    image_id: UUID = Field(description="ID of image")
    bill_type_enum: UtilityType = Field(description="Bill type")
    page_start: int = Field(description="The page where the specific bill starts in the pdf")
    page_end: int = Field(description="The page where the specific bill ends in the pdf")


class UpdateBillRequest(BaseModel):
    """Request containing bill info to update"""
    bill_type_enum: Optional[UtilityType] = Field(default=None, description="Updated bill type")
    bill_type_confidence: Optional[float] = Field(ge=0.0, le=1.0, default=None, description="Updated bill type confidence")
    bill_split: Optional[Tuple[int, int]] = Field(default=None, description="Updated page split for the bill, as a tuple of (start_page, end_page)")
    bill_status: Optional[BillStatusEnum] = Field(default=None, description="Updated bill status")
    parsed_bill: Optional[Dict[str, Any]] = Field(default=None, description="Updated parsed bill data")


class GetJobsSortByOptions(StrEnum):
    """ Possible values for GetJobsSortByOptions query parameter"""
    job_name = "name"
    company_code = "company_code"
    created_at = "created_at"
    updated_at = "updated_at"


class GetJobsQueryParams(BaseModel):
    filter_status: Optional[JobStatusEnum] = Field(default=None, description="Query parameter to access status column of jobs table that is either classifying, awaiting" \
    "confirmation, complete, or failed")
    sort_by: Optional[GetJobsSortByOptions] = Field(default=None, description = "Query parameter to sort return jobs which can be sorted by company_code," \
    "created_at, or updated_at") 
    sort_direction: Optional[SortDirection] = Field(default=None, description="Query paremeter to specify sort direction which is either ASC or DESC")

    @model_validator(mode='after')
    def check_sort_by_and_sort_direction_are_given_together(self):
        """ Make sure when sort_by query paramter is provided, sort_direction is also provided """
        if (self.sort_by is None and self.sort_direction is not None) or (self.sort_by is not None and self.sort_direction is None):
            raise ValueError("When sorting by a column, sort direction needs to be specified")
        return self 
    

class GetJobsResponse(BaseModel):
    """ Reponse containg information for each job from jobs table"""
    job_id: UUID = Field(description="ID of job")
    name: str = Field(description="Name of job")
    company_code: str = Field(description="Code to distinguish company")
    status: JobStatusEnum = Field(description="Status of job")
    created_at: datetime = Field(description="Datetime the job was created")
    updated_at: datetime = Field(description="Datetime the job was updated")


class GetBillsResponse(BaseModel):
    """ Response containing mapping of bill_ids to image_id """
    data: Dict[UUID, List[UUID]] = Field(default_factory=dict, description="image_ID->[bill-ID]")

# Aggregated utility analysis (rates / totals across confirmed bills) and monthly analysis
class JobAnalysisResponseHelper(BaseModel):
    summary: Dict[str, float] = Field(default_factory=dict, description="Holds Aggregated values")
    monthly_rows: List[Dict[str, Any]] = Field(default_factory=list, description="Holds monthly analysis rows")


class JobAnalysisResponse(BaseModel):
    """Per-utility summary figures produced by utility_analysis.*.summary."""
    data: dict[str, JobAnalysisResponseHelper] = Field(
        default_factory=dict,
        description="Map of utility type (e.g. electricity) -> aggregated metrics dict",
    )

# get_bill response schema
class GetBillResponse(BaseModel):
    """Bill row as returned by GET /bill; mirrors nullable columns on Bills."""
    page_start: Optional[int] = Field(default=None, description="Bill start page, if set")
    page_end: Optional[int] = Field(default=None, description="Bill end page, if set")
    error_message: str = Field(default="", description="Error message, if there is one")
    status: BillStatusEnum = Field(description="Status of bill")
    bill_type: Optional[UtilityType] = Field(default=None, description="Classified utility type, if set")
    bill_type_confidence: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Classification confidence when bill_type is set",
    )
    parsed_bill: Dict = Field(default_factory=dict, description="Dictionary containing parsed bill info")
    parsed_bill_validation: Optional[ParsedBillValidation] = Field(
        default=None,
        description="Derived subtotal/total consistency check for parsed_bill (same rules as after parse).",
    )
