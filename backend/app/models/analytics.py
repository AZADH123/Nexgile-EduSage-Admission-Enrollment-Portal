"""Stage A Analytics & Reporting ORM models: Cohort, EnrollmentForecast, SavedReport, ReportSchedule."""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Cohort(Base, TimestampMixin):
    """Represents an institutional admissions cohort with target KPIs and budget allocation."""

    __tablename__ = "cohorts"
    __table_args__ = (Index("ix_cohorts_academic_year", "academic_year"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    cycle_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("admission_cycles.id", ondelete="SET NULL"), nullable=True, index=True
    )
    academic_year: Mapped[str] = mapped_column(String(20), nullable=False)
    target_applications: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    target_enrollments: Mapped[int] = mapped_column(Integer, default=40, nullable=False)
    target_yield_pct: Mapped[float] = mapped_column(Float, default=40.0, nullable=False)
    budget_allocation: Mapped[float] = mapped_column(Numeric(14, 2), default=0.0, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class EnrollmentForecast(Base, TimestampMixin):
    """Persisted advisory enrollment & tuition forecast scenario."""

    __tablename__ = "enrollment_forecasts"
    __table_args__ = (Index("ix_enrollment_forecasts_program_cycle", "program_id", "cycle_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    program_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True
    )
    cycle_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("admission_cycles.id", ondelete="SET NULL"), nullable=True
    )
    created_by_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    model_name: Mapped[str] = mapped_column(
        String(120), default="Institutional Yield Forecast v1 (Advisory)", nullable=False
    )
    projected_applications: Mapped[int] = mapped_column(Integer, nullable=False)
    projected_accepted: Mapped[int] = mapped_column(Integer, nullable=False)
    projected_enrolled: Mapped[int] = mapped_column(Integer, nullable=False)
    projected_yield_pct: Mapped[float] = mapped_column(Float, nullable=False)
    projected_gross_tuition: Mapped[float] = mapped_column(Numeric(14, 2), default=0.0, nullable=False)
    projected_aid_cost: Mapped[float] = mapped_column(Numeric(14, 2), default=0.0, nullable=False)
    projected_net_tuition: Mapped[float] = mapped_column(Numeric(14, 2), default=0.0, nullable=False)
    assumptions: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)


class SavedReport(Base, TimestampMixin):
    """User-defined saved analytics report/view configuration."""

    __tablename__ = "saved_reports"
    __table_args__ = (Index("ix_saved_reports_owner_shared", "owner_id", "is_shared"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    report_type: Mapped[str] = mapped_column(String(64), default="EXECUTIVE", nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    filters: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    is_shared: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    schedules: Mapped[list["ReportSchedule"]] = relationship(
        "ReportSchedule", back_populates="saved_report", cascade="all, delete-orphan"
    )


class ReportSchedule(Base, TimestampMixin):
    """Persisted recurring delivery schedule for a saved report."""

    __tablename__ = "report_schedules"
    __table_args__ = (Index("ix_report_schedules_active_next", "is_active", "next_run_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    saved_report_id: Mapped[int] = mapped_column(
        ForeignKey("saved_reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    frequency: Mapped[str] = mapped_column(String(32), default="WEEKLY", nullable=False)  # DAILY|WEEKLY|MONTHLY
    export_format: Mapped[str] = mapped_column(String(16), default="CSV", nullable=False)  # CSV|EXCEL|PDF
    recipients: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    next_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_status: Mapped[str] = mapped_column(String(32), default="SCHEDULED", nullable=False)

    saved_report: Mapped["SavedReport"] = relationship("SavedReport", back_populates="schedules")
