"""Reviewer, Rubric, ReviewAssignment, ReviewScore, ReviewComment, CommitteeVote, Decision, Appeal, Enrollment."""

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
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import (
    AppealStatus,
    DecisionType,
    DepositStatus,
    RecommendationType,
    ReviewAssignmentStatus,
    TimestampMixin,
)


class Reviewer(Base, TimestampMixin):
    __tablename__ = "reviewers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    department_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    expertise: Mapped[Optional[list[str]]] = mapped_column(JSON, default=list)
    max_capacity: Mapped[int] = mapped_column(Integer, default=25, nullable=False)
    is_committee_member: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="reviewer_profile")
    assignments: Mapped[list["ReviewAssignment"]] = relationship(
        "ReviewAssignment", back_populates="reviewer", cascade="all, delete-orphan"
    )


class AdmissionRubric(Base, TimestampMixin):
    __tablename__ = "admission_rubrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    program_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    criteria: Mapped[list[dict]] = mapped_column(JSON, nullable=False)  # [{key, label, weight, max_score}]
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class ReviewAssignment(Base, TimestampMixin):
    __tablename__ = "review_assignments"
    __table_args__ = (
        UniqueConstraint("application_id", "reviewer_id", name="uq_review_assignments_app_reviewer"),
        Index("ix_review_assignments_status", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reviewer_id: Mapped[int] = mapped_column(
        ForeignKey("reviewers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rubric_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("admission_rubrics.id", ondelete="SET NULL"), nullable=True
    )
    assigned_by_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[ReviewAssignmentStatus] = mapped_column(
        SAEnum(ReviewAssignmentStatus, name="review_assignment_status_enum"),
        default=ReviewAssignmentStatus.ASSIGNED,
        nullable=False,
    )
    conflict_of_interest_declared: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    coi_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommendation: Mapped[Optional[RecommendationType]] = mapped_column(
        SAEnum(RecommendationType, name="recommendation_type_enum"), nullable=True
    )
    weighted_total_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    application: Mapped["Application"] = relationship("Application", back_populates="review_assignments")
    reviewer: Mapped["Reviewer"] = relationship("Reviewer", back_populates="assignments")
    scores: Mapped[list["ReviewScore"]] = relationship(
        "ReviewScore", back_populates="assignment", cascade="all, delete-orphan"
    )
    comments: Mapped[list["ReviewComment"]] = relationship(
        "ReviewComment", back_populates="assignment", cascade="all, delete-orphan"
    )


class ReviewScore(Base, TimestampMixin):
    __tablename__ = "review_scores"
    __table_args__ = (
        UniqueConstraint("assignment_id", "criterion_key", name="uq_review_scores_assignment_criterion"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    assignment_id: Mapped[int] = mapped_column(
        ForeignKey("review_assignments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    criterion_key: Mapped[str] = mapped_column(String(80), nullable=False)
    criterion_label: Mapped[str] = mapped_column(String(150), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    max_score: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    assignment: Mapped["ReviewAssignment"] = relationship("ReviewAssignment", back_populates="scores")


class ReviewComment(Base, TimestampMixin):
    __tablename__ = "review_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    assignment_id: Mapped[int] = mapped_column(
        ForeignKey("review_assignments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_internal: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    assignment: Mapped["ReviewAssignment"] = relationship("ReviewAssignment", back_populates="comments")


class CommitteeVote(Base, TimestampMixin):
    __tablename__ = "committee_votes"
    __table_args__ = (
        UniqueConstraint("application_id", "voter_id", name="uq_committee_votes_app_voter"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    voter_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    vote: Mapped[RecommendationType] = mapped_column(
        SAEnum(RecommendationType, name="committee_vote_enum"), nullable=False
    )
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    application: Mapped["Application"] = relationship("Application", back_populates="committee_votes")


class AdmissionDecision(Base, TimestampMixin):
    __tablename__ = "admission_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    decision: Mapped[DecisionType] = mapped_column(
        SAEnum(DecisionType, name="decision_type_enum"), nullable=False, index=True
    )
    decided_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    human_approved: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    decision_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    conditions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    admission_letter_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    waitlist_rank: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    offer_accepted: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    offer_responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    application: Mapped["Application"] = relationship("Application", back_populates="decision")


class Appeal(Base, TimestampMixin):
    __tablename__ = "appeals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    submitted_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[AppealStatus] = mapped_column(
        SAEnum(AppealStatus, name="appeal_status_enum"), default=AppealStatus.SUBMITTED, nullable=False
    )
    reviewed_by_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    application: Mapped["Application"] = relationship("Application", back_populates="appeals")


class EnrollmentRecord(Base, TimestampMixin):
    __tablename__ = "enrollment_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    enrollment_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    deposit_amount: Mapped[float] = mapped_column(Numeric(10, 2), default=500.0, nullable=False)
    deposit_status: Mapped[DepositStatus] = mapped_column(
        SAEnum(DepositStatus, name="deposit_status_enum"), default=DepositStatus.PENDING, nullable=False
    )
    deposit_paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    enrolled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    tuition_total: Mapped[float] = mapped_column(Numeric(12, 2), default=0.0, nullable=False)
    scholarship_offset: Mapped[float] = mapped_column(Numeric(12, 2), default=0.0, nullable=False)
    net_tuition_due: Mapped[float] = mapped_column(Numeric(12, 2), default=0.0, nullable=False)
    orientation_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    registration_status: Mapped[str] = mapped_column(String(64), default="PENDING", nullable=False)

    application: Mapped["Application"] = relationship("Application", back_populates="enrollment")
