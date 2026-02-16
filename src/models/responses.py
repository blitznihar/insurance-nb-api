from pydantic import BaseModel, Field
from enum import Enum


class DecisionEnum(str, Enum):
    APPROVED = "Approved"
    DECLINED = "Declined"
    MANUAL_REVIEW = "Manual Review"


class TierEnum(str, Enum):
    PREFERRED_PLUS = "Preferred Plus"
    PREFERRED = "Preferred"
    STANDARD_PLUS = "Standard Plus"
    STANDARD = "Standard"
    RATED = "Rated"
    DECLINED = "Declined"


class CustomerLookupResponse(BaseModel):
    customer_id: str
    address: str
    credit_score: int
    history: dict


class StartInterviewResponse(BaseModel):
    thread_id: str
    status: str


class ChatResponse(BaseModel):
    assistant_response: str
    suggested_actions: list[str] | None = None


class TopFactor(BaseModel):
    factor: str
    impact: str


class FinalSubmitResponse(BaseModel):
    decision: DecisionEnum
    tier: TierEnum
    premium_multiplier: float = Field(..., ge=0.75, le=3.0)
    explanation: str
    top_factors: list[TopFactor]
    reconsideration_path: str | None = None


class HealthResponse(BaseModel):
    status: str
    version: str


class ReadyResponse(BaseModel):
    status: str
    dependencies: dict[str, str]