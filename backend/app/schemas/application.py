"""Application, Answer, Document, and Verification Pydantic v2 schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.base import ApplicationStatus, DocumentType, FeeStatus, VerificationStatus
from app.schemas.common import ORMBase


class ApplicationAnswerInput(BaseModel):
    field_key: str = Field(..., min_length=1, max_length=100)
    field_label: str = Field(..., min_length=1, max_length=200)
    answer_value: Optional[str] = None


class ApplicationAnswerResponse(ORMBase):
    id: int
    field_key: str
    field_label: str
    answer_value: Optional[str] = None


class ApplicationCreate(BaseModel):
    program_id: int = Field(..., gt=0)
    cycle_id: int = Field(..., gt=0)
    personal_statement: Optional[str] = Field(default=None, max_length=10000)
    source_channel: Optional[str] = Field(default="Direct Portal", max_length=80)
    answers: list[ApplicationAnswerInput] = Field(default_factory=list)
    gpa_snapshot: Optional[float] = Field(default=None, ge=0.0, le=4.0)


class ApplicationUpdate(BaseModel):
    personal_statement: Optional[str] = Field(default=None, max_length=10000)
    source_channel: Optional[str] = Field(default=None, max_length=80)
    answers: Optional[list[ApplicationAnswerInput]] = None
    gpa_snapshot: Optional[float] = Field(default=None, ge=0.0, le=4.0)


class ApplicationStatusTransition(BaseModel):
    status: ApplicationStatus
    reason: Optional[str] = Field(default=None, max_length=500)


class FeeUpdateRequest(BaseModel):
    fee_status: FeeStatus


class DocumentVerificationRequest(BaseModel):
    status: VerificationStatus
    notes: Optional[str] = Field(default=None, max_length=1000)


class DocumentVerificationResponse(ORMBase):
    id: int
    document_id: int
    verified_by_id: int
    status: VerificationStatus
    notes: Optional[str] = None
    verified_at: datetime


class DocumentResponse(ORMBase):
    id: int
    application_id: int
    uploaded_by_id: int
    document_type: DocumentType
    original_filename: str
    stored_path: str
    mime_type: str
    file_size_bytes: int
    verification_status: VerificationStatus
    ocr_extracted_text: Optional[str] = None
    is_required: bool
    created_at: datetime
    verifications: list[DocumentVerificationResponse] = Field(default_factory=list)


class ApplicationResponse(ORMBase):
    id: int
    application_number: str
    student_id: int
    student_name: Optional[str] = None
    student_email: Optional[str] = None
    program_id: int
    program_name: Optional[str] = None
    program_code: Optional[str] = None
    cycle_id: int
    cycle_name: Optional[str] = None
    status: ApplicationStatus
    personal_statement: Optional[str] = None
    gpa_snapshot: Optional[float] = None
    fee_status: FeeStatus
    fee_paid_at: Optional[datetime] = None
    submitted_at: Optional[datetime] = None
    source_channel: Optional[str] = None
    status_history: list[dict] = Field(default_factory=list)
    missing_documents: list[str] = Field(default_factory=list)
    answers: list[ApplicationAnswerResponse] = Field(default_factory=list)
    document_count: int = 0
    created_at: datetime
    updated_at: datetime
