"""Application, ApplicationAnswer, Document, and DocumentVerification models."""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import ApplicationStatus, DocumentType, FeeStatus, TimestampMixin, VerificationStatus


class Application(Base, TimestampMixin):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("student_id", "program_id", "cycle_id", name="uq_applications_student_program_cycle"),
        Index("ix_applications_status", "status"),
        Index("ix_applications_program_cycle", "program_id", "cycle_id"),
        Index("ix_applications_submitted_at", "submitted_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    program_id: Mapped[int] = mapped_column(ForeignKey("programs.id", ondelete="RESTRICT"), nullable=False, index=True)
    cycle_id: Mapped[int] = mapped_column(
        ForeignKey("admission_cycles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    status: Mapped[ApplicationStatus] = mapped_column(
        SAEnum(ApplicationStatus, name="application_status_enum"),
        default=ApplicationStatus.DRAFT,
        nullable=False,
    )
    personal_statement: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    gpa_snapshot: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fee_status: Mapped[FeeStatus] = mapped_column(
        SAEnum(FeeStatus, name="fee_status_enum"),
        default=FeeStatus.UNPAID,
        nullable=False,
    )
    fee_paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    source_channel: Mapped[Optional[str]] = mapped_column(String(80), nullable=True, default="Direct Portal")
    status_history: Mapped[Optional[list[dict]]] = mapped_column(JSON, default=list)

    student: Mapped["Student"] = relationship("Student", back_populates="applications")
    program: Mapped["Program"] = relationship("Program", back_populates="applications")
    cycle: Mapped["AdmissionCycle"] = relationship("AdmissionCycle", back_populates="applications")
    answers: Mapped[list["ApplicationAnswer"]] = relationship(
        "ApplicationAnswer", back_populates="application", cascade="all, delete-orphan"
    )
    documents: Mapped[list["Document"]] = relationship(
        "Document", back_populates="application", cascade="all, delete-orphan"
    )
    review_assignments: Mapped[list["ReviewAssignment"]] = relationship(
        "ReviewAssignment", back_populates="application", cascade="all, delete-orphan"
    )
    committee_votes: Mapped[list["CommitteeVote"]] = relationship(
        "CommitteeVote", back_populates="application", cascade="all, delete-orphan"
    )
    decision: Mapped[Optional["AdmissionDecision"]] = relationship(
        "AdmissionDecision", back_populates="application", uselist=False, cascade="all, delete-orphan"
    )
    enrollment: Mapped[Optional["EnrollmentRecord"]] = relationship(
        "EnrollmentRecord", back_populates="application", uselist=False, cascade="all, delete-orphan"
    )
    appeals: Mapped[list["Appeal"]] = relationship(
        "Appeal", back_populates="application", cascade="all, delete-orphan"
    )


class ApplicationAnswer(Base, TimestampMixin):
    __tablename__ = "application_answers"
    __table_args__ = (
        UniqueConstraint("application_id", "field_key", name="uq_application_answers_app_field"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    field_key: Mapped[str] = mapped_column(String(100), nullable=False)
    field_label: Mapped[str] = mapped_column(String(200), nullable=False)
    answer_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    application: Mapped["Application"] = relationship("Application", back_populates="answers")


class Document(Base, TimestampMixin):
    __tablename__ = "documents"
    __table_args__ = (
        Index("ix_documents_app_type", "application_id", "document_type"),
        Index("ix_documents_verification_status", "verification_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    uploaded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    document_type: Mapped[DocumentType] = mapped_column(
        SAEnum(DocumentType, name="document_type_enum"), nullable=False
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)  # Relative path on persistent disk
    mime_type: Mapped[str] = mapped_column(String(120), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        SAEnum(VerificationStatus, name="verification_status_enum"),
        default=VerificationStatus.PENDING,
        nullable=False,
    )
    ocr_extracted_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    application: Mapped["Application"] = relationship("Application", back_populates="documents")
    verifications: Mapped[list["DocumentVerification"]] = relationship(
        "DocumentVerification", back_populates="document", cascade="all, delete-orphan"
    )


class DocumentVerification(Base, TimestampMixin):
    __tablename__ = "document_verifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    verified_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[VerificationStatus] = mapped_column(
        SAEnum(VerificationStatus, name="doc_verif_status_enum"), nullable=False
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    document: Mapped["Document"] = relationship("Document", back_populates="verifications")
