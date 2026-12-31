"""Pydantic v2 schemas for Stage A Analytics, Cohorts, Forecasts, Scenarios, Saved Reports & Schedules."""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import ORMBase


class CohortCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    code: str = Field(..., min_length=2, max_length=40)
    cycle_id: Optional[int] = Field(default=None, gt=0)
    academic_year: str = Field(..., min_length=4, max_length=20)
    target_applications: int = Field(default=100, ge=0, le=100000)
    target_enrollments: int = Field(default=40, ge=0, le=100000)
    target_yield_pct: float = Field(default=40.0, ge=0.0, le=100.0)
    budget_allocation: float = Field(default=0.0, ge=0.0)
    notes: Optional[str] = Field(default=None, max_length=2000)


class CohortResponse(ORMBase):
    id: int
    name: str
    code: str
    cycle_id: Optional[int] = None
    cycle_name: Optional[str] = None
    academic_year: str
    target_applications: int
    target_enrollments: int
    target_yield_pct: float
    budget_allocation: float
    actual_applications: int = 0
    actual_accepted: int = 0
    actual_enrolled: int = 0
    actual_yield_pct: float = 0.0
    notes: Optional[str] = None
    created_at: datetime


class ForecastCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=180)
    program_id: Optional[int] = Field(default=None, gt=0)
    cycle_id: Optional[int] = Field(default=None, gt=0)
    application_growth_pct: float = Field(default=10.0, ge=-80.0, le=300.0)
    acceptance_rate_override_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    yield_rate_delta_pct: float = Field(default=0.0, ge=-50.0, le=50.0)
    aid_budget_pct_of_tuition: float = Field(default=18.0, ge=0.0, le=100.0)


class ForecastResponse(ORMBase):
    id: int
    program_id: Optional[int] = None
    cycle_id: Optional[int] = None
    name: str
    model_name: str
    projected_applications: int
    projected_accepted: int
    projected_enrolled: int
    projected_yield_pct: float
    projected_gross_tuition: float
    projected_aid_cost: float
    projected_net_tuition: float
    assumptions: dict[str, Any] = Field(default_factory=dict)
    human_review_required: bool = True
    created_at: datetime


class ScenarioRequest(BaseModel):
    tuition_change_pct: float = Field(default=0.0, ge=-50.0, le=100.0)
    aid_budget_change_pct: float = Field(default=0.0, ge=-80.0, le=200.0)
    yield_delta_pct: float = Field(default=0.0, ge=-40.0, le=40.0)
    capacity_change_pct: float = Field(default=0.0, ge=-50.0, le=150.0)


class SavedReportCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=180)
    report_type: Literal["EXECUTIVE", "OPERATIONAL", "FUNNEL", "COHORT", "FINANCIAL", "RECRUITMENT"] = "EXECUTIVE"
    description: Optional[str] = Field(default=None, max_length=1000)
    filters: dict[str, Any] = Field(default_factory=dict)
    is_shared: bool = False


class SavedReportResponse(ORMBase):
    id: int
    owner_id: int
    owner_name: Optional[str] = None
    name: str
    report_type: str
    description: Optional[str] = None
    filters: dict[str, Any] = Field(default_factory=dict)
    is_shared: bool
    last_run_at: Optional[datetime] = None
    created_at: datetime


class ReportScheduleCreate(BaseModel):
    saved_report_id: int = Field(..., gt=0)
    frequency: Literal["DAILY", "WEEKLY", "MONTHLY"] = "WEEKLY"
    export_format: Literal["CSV", "EXCEL", "PDF"] = "CSV"
    recipients: list[EmailStr] = Field(..., min_length=1, max_length=20)
    is_active: bool = True


class ReportScheduleResponse(ORMBase):
    id: int
    saved_report_id: int
    saved_report_name: Optional[str] = None
    frequency: str
    export_format: str
    recipients: list[str]
    is_active: bool
    next_run_at: Optional[datetime] = None
    last_status: str
    created_at: datetime
