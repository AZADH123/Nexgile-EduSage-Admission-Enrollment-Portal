"""Review, Rubric, CommitteeVote, Decision, Appeal, and Enrollment schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from app.models.base import (
    AppealStatus,
    DecisionType,
    DepositStatus,
    RecommendationType,
    ReviewAssignmentStatus,
)
from app.schemas.common import ORMBase


class ReviewerCreate(BaseModel):
    user_id: int = Field(..., gt=0)
    department_id: Optional[int] = None
    title: Optional[str] = Field(default=None, max_length=120)
    expertise: list[str] = Field(default_factory=list)
    max_capacity: int = Field(default=25, ge=1, le=500)
    is_committee_member: bool = False


class ReviewerResponse(ORMBase):
    id: int
    user_id: int
    full_name: Optional[str] = None
    email: Optional[str] = None
    department_id: Optional[int] = None
    title: Optional[str] = None
    expertise: list[str] = Field(default_factory=list)
    max_capacity: int
    is_committee_member: bool
    is_available: bool
    active_assignments: int = 0
    completed_assignments: int = 0


class RubricCriterion(BaseModel):
    key: str = Field(..., min_length=1, max_length=80)
    label: str = Field(..., min_length=1, max_length=150)
    weight: float = Field(..., gt=0, le=100)
    max_score: float = Field(default=10.0, gt=0, le=100)


class RubricCreate(BaseModel):
    program_id: Optional[int] = None
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = None
    criteria: list[RubricCriterion] = Field(..., min_length=1)


class RubricResponse(ORMBase):
    id: int
    program_id: Optional[int] = None
    name: str
    description: Optional[str] = None
    criteria: list[dict]
    is_active: bool


class ReviewAssignmentCreate(BaseModel):
    application_id: int = Field(..., gt=0)
    reviewer_id: int = Field(..., gt=0)
    rubric_id: Optional[int] = None
    due_date: Optional[datetime] = None


class COIDeclarationRequest(BaseModel):
    conflict_of_interest_declared: bool
    coi_details: Optional[str] = Field(default=None, max_length=1000)


class ReviewScoreInput(BaseModel):
    criterion_key: str = Field(..., min_length=1, max_length=80)
    criterion_label: str = Field(..., min_length=1, max_length=150)
    score: float = Field(..., ge=0)
    max_score: float = Field(default=10.0, gt=0)
    weight: float = Field(default=1.0, gt=0)
    notes: Optional[str] = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validate_score_bounds(self) -> "ReviewScoreInput":
        if self.score > self.max_score:
            raise ValueError(f"score ({self.score}) cannot exceed max_score ({self.max_score})")
        return self


class ReviewCreate(BaseModel):
    """Submit evaluation scores, recommendation, and optional comment."""

    assignment_id: int = Field(..., gt=0)
    scores: list[ReviewScoreInput] = Field(..., min_length=1)
    recommendation: RecommendationType
    comment: Optional[str] = Field(default=None, max_length=4000)
    is_internal: bool = True


class ReviewCommentCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000)
    is_internal: bool = True


class ReviewScoreResponse(ORMBase):
    id: int
    criterion_key: str
    criterion_label: str
    score: float
    max_score: float
    weight: float
    notes: Optional[str] = None


class ReviewCommentResponse(ORMBase):
    id: int
    assignment_id: int
    author_id: int
    author_name: Optional[str] = None
    content: str
    is_internal: bool
    created_at: datetime


class ReviewResponse(ORMBase):
    id: int
    application_id: int
    application_number: Optional[str] = None
    student_name: Optional[str] = None
    program_name: Optional[str] = None
    student_gpa: Optional[float] = None
    reviewer_id: int
    reviewer_name: Optional[str] = None
    rubric_id: Optional[int] = None
    status: ReviewAssignmentStatus
    conflict_of_interest_declared: bool
    coi_details: Optional[str] = None
    recommendation: Optional[RecommendationType] = None
    weighted_total_score: Optional[float] = None
    due_date: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    scores: list[ReviewScoreResponse] = Field(default_factory=list)
    comments: list[ReviewCommentResponse] = Field(default_factory=list)
    created_at: datetime


class CommitteeVoteCreate(BaseModel):
    application_id: int = Field(..., gt=0)
    vote: RecommendationType
    rationale: Optional[str] = Field(default=None, max_length=2000)


class CommitteeVoteResponse(ORMBase):
    id: int
    application_id: int
    voter_id: int
    voter_name: Optional[str] = None
    vote: RecommendationType
    rationale: Optional[str] = None
    created_at: datetime


class AdmissionDecisionCreate(BaseModel):
    application_id: int = Field(..., gt=0)
    decision: DecisionType
    human_approved: bool = Field(..., description="Final admission decisions require explicit human approval.")
    rationale: Optional[str] = Field(default=None, max_length=3000)
    conditions: Optional[str] = Field(default=None, max_length=2000)
    waitlist_rank: Optional[int] = Field(default=None, ge=1)

    @model_validator(mode="after")
    def require_human_approval(self) -> "AdmissionDecisionCreate":
        if not self.human_approved:
            raise ValueError("Automated models cannot finalize admission decisions without human approval.")
        return self


class OfferResponseRequest(BaseModel):
    accept: bool


class AdmissionDecisionResponse(ORMBase):
    id: int
    application_id: int
    application_number: Optional[str] = None
    student_name: Optional[str] = None
    program_name: Optional[str] = None
    decision: DecisionType
    decided_by_id: int
    decided_by_name: Optional[str] = None
    human_approved: bool
    decision_date: datetime
    rationale: Optional[str] = None
    conditions: Optional[str] = None
    admission_letter_content: Optional[str] = None
    waitlist_rank: Optional[int] = None
    offer_accepted: Optional[bool] = None
    offer_responded_at: Optional[datetime] = None


class AppealCreate(BaseModel):
    application_id: int = Field(..., gt=0)
    reason: str = Field(..., min_length=10, max_length=2000)
    supporting_details: Optional[str] = Field(default=None, max_length=4000)


class AppealResolveRequest(BaseModel):
    status: AppealStatus
    resolution_notes: str = Field(..., min_length=5, max_length=2000)


class AppealResponse(ORMBase):
    id: int
    application_id: int
    application_number: Optional[str] = None
    submitted_by_id: int
    reason: str
    supporting_details: Optional[str] = None
    status: AppealStatus
    reviewed_by_id: Optional[int] = None
    resolution_notes: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime


class EnrollmentUpdate(BaseModel):
    deposit_status: Optional[DepositStatus] = None
    orientation_completed: Optional[bool] = None
    registration_status: Optional[str] = Field(default=None, max_length=64)


class EnrollmentResponse(ORMBase):
    id: int
    application_id: int
    application_number: Optional[str] = None
    student_name: Optional[str] = None
    program_name: Optional[str] = None
    enrollment_number: str
    deposit_amount: float
    deposit_status: DepositStatus
    deposit_paid_at: Optional[datetime] = None
    enrolled_at: Optional[datetime] = None
    tuition_total: float
    scholarship_offset: float
    net_tuition_due: float
    orientation_completed: bool
    registration_status: str
    created_at: datetime
