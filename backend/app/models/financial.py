"""Scholarship, ScholarshipApplication, and FinancialAidAward models."""

from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import ScholarshipApplicationStatus, TimestampMixin


class Scholarship(Base, TimestampMixin):
    __tablename__ = "scholarships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, index=True)
    category: Mapped[str] = mapped_column(String(64), default="MERIT", nullable=False)  # MERIT|NEED|ATHLETIC|DIVERSITY
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    total_budget: Mapped[float] = mapped_column(Numeric(14, 2), default=100000.0, nullable=False)
    max_awards: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    min_gpa: Mapped[float] = mapped_column(Float, default=3.0, nullable=False)
    eligibility_criteria: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    deadline: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    program_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    applications: Mapped[list["ScholarshipApplication"]] = relationship(
        "ScholarshipApplication", back_populates="scholarship", cascade="all, delete-orphan"
    )


class ScholarshipApplication(Base, TimestampMixin):
    __tablename__ = "scholarship_applications"
    __table_args__ = (
        UniqueConstraint("scholarship_id", "student_id", name="uq_scholarship_apps_schol_student"),
        Index("ix_scholarship_apps_status", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    scholarship_id: Mapped[int] = mapped_column(
        ForeignKey("scholarships.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    admission_application_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("applications.id", ondelete="SET NULL"), nullable=True
    )
    essay: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    household_income: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True)
    financial_need_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[ScholarshipApplicationStatus] = mapped_column(
        SAEnum(ScholarshipApplicationStatus, name="scholarship_app_status_enum"),
        default=ScholarshipApplicationStatus.SUBMITTED,
        nullable=False,
    )
    appeal_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verification_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_by_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    scholarship: Mapped["Scholarship"] = relationship("Scholarship", back_populates="applications")
    student: Mapped["Student"] = relationship("Student", back_populates="scholarship_applications")
    award: Mapped[Optional["FinancialAidAward"]] = relationship(
        "FinancialAidAward", back_populates="scholarship_application", uselist=False, cascade="all, delete-orphan"
    )


class FinancialAidAward(Base, TimestampMixin):
    __tablename__ = "financial_aid_awards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    scholarship_application_id: Mapped[int] = mapped_column(
        ForeignKey("scholarship_applications.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    awarded_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    award_type: Mapped[str] = mapped_column(String(64), default="SCHOLARSHIP", nullable=False)  # SCHOLARSHIP|GRANT|WAIVER
    awarded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    awarded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="OFFERED", nullable=False)  # OFFERED|ACCEPTED|DECLINED|DISBURSED
    disbursement_term: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    scholarship_application: Mapped["ScholarshipApplication"] = relationship(
        "ScholarshipApplication", back_populates="award"
    )
