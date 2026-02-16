from pydantic import BaseModel, EmailStr, Field, field_validator
from ..utils.validators import validate_ssn_strict


class CustomerLookupRequest(BaseModel):
    """Customer lookup request with SSN validation"""
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    ssn: str = Field(..., description="SSN in format XXX-XX-XXXX")

    @field_validator('ssn')
    @classmethod
    def validate_ssn(cls, v: str) -> str:
        """Validate SSN format and business rules"""
        return validate_ssn_strict(v)


class StartInterviewRequest(BaseModel):
    """Start interview request"""
    customer_id: str = Field(..., min_length=1)


class ChatRequest(BaseModel):
    """Chat message request"""
    thread_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1, max_length=2000)


class FinalSubmitRequest(BaseModel):
    """Final decision request"""
    thread_id: str = Field(..., min_length=1)
    customer_id: str = Field(..., min_length=1)