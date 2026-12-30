"""Institution, Department, Program, AdmissionCycle, Student, and Transcript schemas."""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.schemas.common import ORMBase, validate_phone


class InstitutionCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    code: str = Field(..., min_length=2, max_length=32)
    country: str = Field(default="United States", max_length=100)
    city: Optional[str] = Field(default=None, max_length=100)
    website: Optional[str] = Field(default=None, max_length=255)
    contact_email: Optional[EmailStr] = None
    description: Optional[str] = None


class InstitutionResponse(ORMBase):
    id: int
    name: str
    code: str
    country: str
    city: Optional[str] = None
    website: Optional[str] = None
    contact_email: Optional[str] = None
    description: Optional[str] = None
    is_active: bool
    created_at: datetime


class DepartmentCreate(BaseModel):
    institution_id: int = Field(..., gt=0)
    name: str = Field(..., min_length=2, max_length=180)
    code: str = Field(..., min_length=2, max_length=32)
    head_name: Optional[str] = Field(default=None, max_length=150)
    description: Optional[str] = None


class DepartmentResponse(ORMBase):
    id: int
    institution_id: int
    name: str
    code: str
    head_name: Optional[str] = None
    description: Optional[str] = None


class ProgramFormField(BaseModel):
    key: str = Field(..., min_length=1, max_length=80)
    label: str = Field(..., min_length=1, max_length=200)
    type: str = Field(default="text")  # text | textarea | select | number | checkbox | date
    required: bool = False
    options: list[str] = Field(default_factory=list)
    placeholder: Optional[str] = None


class ProgramCreate(BaseModel):
    department_id: int = Field(..., gt=0)
    name: str = Field(..., min_length=2, max_length=200)
    code: str = Field(..., min_length=2, max_length=32)
    degree_level: str = Field(..., min_length=2, max_length=64)
    duration_months: int = Field(default=24, ge=1, le=120)
    tuition_fee: float = Field(default=0.0, ge=0)
    application_fee: float = Field(default=75.0, ge=0)
    deposit_amount: float = Field(default=500.0, ge=0)
    capacity: int = Field(default=100, ge=1, le=10000)
    min_gpa: float = Field(default=2.5, ge=0.0, le=4.0)
    description: Optional[str] = None
    required_documents: list[str] = Field(default_factory=lambda: ["TRANSCRIPT", "IDENTITY_PROOF", "STATEMENT_OF_PURPOSE"])
    dynamic_form_schema: list[ProgramFormField] = Field(default_factory=list)
    eligibility_criteria: dict = Field(default_factory=dict)


class ProgramUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    degree_level: Optional[str] = None
    duration_months: Optional[int] = Field(default=None, ge=1, le=120)
    tuition_fee: Optional[float] = Field(default=None, ge=0)
    application_fee: Optional[float] = Field(default=None, ge=0)
    deposit_amount: Optional[float] = Field(default=None, ge=0)
    capacity: Optional[int] = Field(default=None, ge=1, le=10000)
    min_gpa: Optional[float] = Field(default=None, ge=0.0, le=4.0)
    description: Optional[str] = None
    required_documents: Optional[list[str]] = None
    dynamic_form_schema: Optional[list[ProgramFormField]] = None
    eligibility_criteria: Optional[dict] = None
    is_active: Optional[bool] = None


class ProgramResponse(ORMBase):
    id: int
    department_id: int
    department_name: Optional[str] = None
    institution_name: Optional[str] = None
    name: str
    code: str
    degree_level: str
    duration_months: int
    tuition_fee: float
    application_fee: float
    deposit_amount: float
    capacity: int
    min_gpa: float
    description: Optional[str] = None
    required_documents: list[str] = Field(default_factory=list)
    dynamic_form_schema: list[dict] = Field(default_factory=list)
    eligibility_criteria: dict = Field(default_factory=dict)
    is_active: bool
    application_count: int = 0


class AdmissionCycleCreate(BaseModel):
    institution_id: int = Field(..., gt=0)
    name: str = Field(..., min_length=2, max_length=120)
    code: str = Field(..., min_length=2, max_length=32)
    start_date: date
    application_deadline: date
    decision_date: Optional[date] = None
    enrollment_deadline: Optional[date] = None
    is_active: bool = True

    @model_validator(mode="after")
    def validate_dates(self) -> "AdmissionCycleCreate":
        if self.application_deadline < self.start_date:
            raise ValueError("application_deadline must be on or after start_date")
        if self.decision_date and self.decision_date < self.application_deadline:
            raise ValueError("decision_date must be on or after application_deadline")
        return self


class AdmissionCycleResponse(ORMBase):
    id: int
    institution_id: int
    name: str
    code: str
    start_date: date
    application_deadline: date
    decision_date: Optional[date] = None
    enrollment_deadline: Optional[date] = None
    is_active: bool


class StudentCreate(BaseModel):
    date_of_birth: Optional[date] = None
    gender: Optional[str] = Field(default=None, max_length=32)
    nationality: Optional[str] = Field(default=None, max_length=100)
    address: Optional[str] = Field(default=None, max_length=255)
    city: Optional[str] = Field(default=None, max_length=100)
    state: Optional[str] = Field(default=None, max_length=100)
    postal_code: Optional[str] = Field(default=None, max_length=20)
    country: Optional[str] = Field(default=None, max_length=100)
    guardian_name: Optional[str] = Field(default=None, max_length=150)
    guardian_email: Optional[EmailStr] = None
    guardian_phone: Optional[str] = Field(default=None, max_length=30)
    high_school_name: Optional[str] = Field(default=None, max_length=200)
    previous_institution: Optional[str] = Field(default=None, max_length=200)
    graduation_year: Optional[int] = Field(default=None, ge=1960, le=2035)
    calculated_gpa: Optional[float] = Field(default=None, ge=0.0, le=4.0)
    test_score_sat: Optional[int] = Field(default=None, ge=400, le=1600)
    test_score_gre: Optional[int] = Field(default=None, ge=260, le=340)
    test_score_toefl: Optional[int] = Field(default=None, ge=0, le=120)
    first_generation: bool = False
    bio: Optional[str] = Field(default=None, max_length=2000)

    @field_validator("guardian_phone")
    @classmethod
    def check_guardian_phone(cls, v: Optional[str]) -> Optional[str]:
        return validate_phone(v)

    @field_validator("date_of_birth")
    @classmethod
    def check_dob(cls, v: Optional[date]) -> Optional[date]:
        if v and v >= date.today():
            raise ValueError("date_of_birth must be in the past")
        return v


class StudentUpdate(StudentCreate):
    pass


class TranscriptCreate(BaseModel):
    institution_name: str = Field(..., min_length=2, max_length=200)
    term: str = Field(..., min_length=2, max_length=64)
    course_name: str = Field(..., min_length=1, max_length=180)
    course_code: Optional[str] = Field(default=None, max_length=32)
    credits: float = Field(..., gt=0, le=15)
    grade_letter: str = Field(..., min_length=1, max_length=4)


class TranscriptResponse(ORMBase):
    id: int
    student_id: int
    institution_name: str
    term: str
    course_name: str
    course_code: Optional[str] = None
    credits: float
    grade_letter: str
    grade_points: float
    is_verified: bool
    created_at: datetime


class StudentResponse(ORMBase):
    id: int
    user_id: int
    student_number: str
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    nationality: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    guardian_name: Optional[str] = None
    guardian_email: Optional[str] = None
    guardian_phone: Optional[str] = None
    high_school_name: Optional[str] = None
    previous_institution: Optional[str] = None
    graduation_year: Optional[int] = None
    calculated_gpa: Optional[float] = None
    test_score_sat: Optional[int] = None
    test_score_gre: Optional[int] = None
    test_score_toefl: Optional[int] = None
    first_generation: bool = False
    bio: Optional[str] = None
    profile_completion_pct: int = 0
    created_at: datetime
