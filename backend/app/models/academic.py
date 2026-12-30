"""Institution, Department, Program, AdmissionCycle, Student, and Transcript models."""

from datetime import date
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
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
from app.models.base import TimestampMixin


class Institution(Base, TimestampMixin):
    __tablename__ = "institutions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, index=True)
    country: Mapped[str] = mapped_column(String(100), default="United States", nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    contact_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    departments: Mapped[list["Department"]] = relationship(
        "Department", back_populates="institution", cascade="all, delete-orphan"
    )
    cycles: Mapped[list["AdmissionCycle"]] = relationship(
        "AdmissionCycle", back_populates="institution", cascade="all, delete-orphan"
    )


class Department(Base, TimestampMixin):
    __tablename__ = "departments"
    __table_args__ = (UniqueConstraint("institution_id", "code", name="uq_departments_inst_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    institution_id: Mapped[int] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    head_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    institution: Mapped["Institution"] = relationship("Institution", back_populates="departments")
    programs: Mapped[list["Program"]] = relationship(
        "Program", back_populates="department", cascade="all, delete-orphan"
    )


class Program(Base, TimestampMixin):
    __tablename__ = "programs"
    __table_args__ = (
        UniqueConstraint("department_id", "code", name="uq_programs_dept_code"),
        Index("ix_programs_degree_level", "degree_level"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    degree_level: Mapped[str] = mapped_column(String(64), nullable=False)  # Undergraduate, Graduate, Doctorate, Certificate
    duration_months: Mapped[int] = mapped_column(Integer, default=24, nullable=False)
    tuition_fee: Mapped[float] = mapped_column(Numeric(12, 2), default=0.0, nullable=False)
    application_fee: Mapped[float] = mapped_column(Numeric(10, 2), default=75.0, nullable=False)
    deposit_amount: Mapped[float] = mapped_column(Numeric(10, 2), default=500.0, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    min_gpa: Mapped[float] = mapped_column(Float, default=2.5, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    required_documents: Mapped[Optional[list[str]]] = mapped_column(JSON, default=list)
    dynamic_form_schema: Mapped[Optional[list[dict]]] = mapped_column(JSON, default=list)
    eligibility_criteria: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    department: Mapped["Department"] = relationship("Department", back_populates="programs")
    applications: Mapped[list["Application"]] = relationship("Application", back_populates="program")


class AdmissionCycle(Base, TimestampMixin):
    __tablename__ = "admission_cycles"
    __table_args__ = (UniqueConstraint("institution_id", "code", name="uq_cycles_inst_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    institution_id: Mapped[int] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    application_deadline: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    decision_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    enrollment_deadline: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    institution: Mapped["Institution"] = relationship("Institution", back_populates="cycles")
    applications: Mapped[list["Application"]] = relationship("Application", back_populates="cycle")


class Student(Base, TimestampMixin):
    __tablename__ = "students"
    __table_args__ = (Index("ix_students_nationality", "nationality"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    student_number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    date_of_birth: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    gender: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    nationality: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    postal_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    country: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    guardian_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    guardian_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    guardian_phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    high_school_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    previous_institution: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    graduation_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    calculated_gpa: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    test_score_sat: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    test_score_gre: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    test_score_toefl: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    first_generation: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="student_profile")
    applications: Mapped[list["Application"]] = relationship(
        "Application", back_populates="student", cascade="all, delete-orphan"
    )
    transcripts: Mapped[list["Transcript"]] = relationship(
        "Transcript", back_populates="student", cascade="all, delete-orphan"
    )
    scholarship_applications: Mapped[list["ScholarshipApplication"]] = relationship(
        "ScholarshipApplication", back_populates="student", cascade="all, delete-orphan"
    )


class Transcript(Base, TimestampMixin):
    __tablename__ = "transcripts"
    __table_args__ = (Index("ix_transcripts_student_id", "student_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    institution_name: Mapped[str] = mapped_column(String(200), nullable=False)
    term: Mapped[str] = mapped_column(String(64), nullable=False)
    course_name: Mapped[str] = mapped_column(String(180), nullable=False)
    course_code: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    credits: Mapped[float] = mapped_column(Float, default=3.0, nullable=False)
    grade_letter: Mapped[str] = mapped_column(String(4), nullable=False)
    grade_points: Mapped[float] = mapped_column(Float, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    student: Mapped["Student"] = relationship("Student", back_populates="transcripts")
