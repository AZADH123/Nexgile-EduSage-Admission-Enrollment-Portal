"""Scholarship, Financial Aid, Award, and Tuition Projection schemas."""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.base import ScholarshipApplicationStatus
from app.schemas.common import ORMBase


class ScholarshipCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    code: str = Field(..., min_length=2, max_length=32)
    category: str = Field(default="MERIT", max_length=64)
    description: Optional[str] = None
    amount: float = Field(..., gt=0, le=500000)
    total_budget: float = Field(default=100000.0, gt=0)
    max_awards: int = Field(default=20, ge=1, le=5000)
    min_gpa: float = Field(default=3.0, ge=0.0, le=4.0)
    eligibility_criteria: dict = Field(default_factory=dict)
    deadline: Optional[date] = None
    program_id: Optional[int] = None


class ScholarshipResponse(ORMBase):
    id: int
    name: str
    code: str
    category: str
    description: Optional[str] = None
    amount: float
    total_budget: float
    max_awards: int
    min_gpa: float
    eligibility_criteria: dict = Field(default_factory=dict)
    deadline: Optional[date] = None
    program_id: Optional[int] = None
    is_active: bool
    application_count: int = 0
    awarded_count: int = 0
    total_awarded: float = 0.0
    created_at: datetime


class ScholarshipApplicationCreate(BaseModel):
    scholarship_id: int = Field(..., gt=0)
    admission_application_id: Optional[int] = None
    essay: Optional[str] = Field(default=None, max_length=6000)
    household_income: Optional[float] = Field(default=None, ge=0)


class ScholarshipVerifyRequest(BaseModel):
    financial_need_verified: bool
    status: ScholarshipApplicationStatus
    verification_notes: Optional[str] = Field(default=None, max_length=1500)


class FinancialAidAwardCreate(BaseModel):
    scholarship_application_id: int = Field(..., gt=0)
    awarded_amount: float = Field(..., gt=0, le=500000)
    award_type: str = Field(default="SCHOLARSHIP", max_length=64)
    disbursement_term: Optional[str] = Field(default="Fall 2026", max_length=64)
    notes: Optional[str] = Field(default=None, max_length=1500)


class FinancialAidAppealRequest(BaseModel):
    appeal_reason: str = Field(..., min_length=10, max_length=2000)


class FinancialAidResponse(ORMBase):
    id: int
    scholarship_application_id: int
    scholarship_name: Optional[str] = None
    student_name: Optional[str] = None
    awarded_amount: float
    award_type: str
    awarded_by_id: int
    awarded_at: datetime
    status: str
    disbursement_term: Optional[str] = None
    notes: Optional[str] = None


class ScholarshipApplicationResponse(ORMBase):
    id: int
    scholarship_id: int
    scholarship_name: Optional[str] = None
    scholarship_amount: Optional[float] = None
    student_id: int
    student_name: Optional[str] = None
    student_gpa: Optional[float] = None
    admission_application_id: Optional[int] = None
    essay: Optional[str] = None
    household_income: Optional[float] = None
    financial_need_verified: bool
    status: ScholarshipApplicationStatus
    appeal_reason: Optional[str] = None
    verification_notes: Optional[str] = None
    submitted_at: Optional[datetime] = None
    award: Optional[FinancialAidResponse] = None
    created_at: datetime
