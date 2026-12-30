"""Reviewer management, rubrics, assignments, COI, weighted scoring, comments, and committee voting."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, has_any_role, require_roles
from app.core.database import get_db
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.models.academic import Student
from app.models.application import Application
from app.models.auth import User
from app.models.base import ApplicationStatus, ReviewAssignmentStatus, RoleName
from app.models.review import (
    AdmissionRubric,
    CommitteeVote,
    ReviewAssignment,
    ReviewComment,
    Reviewer,
    ReviewScore,
)
from app.schemas.review import (
    COIDeclarationRequest,
    CommitteeVoteCreate,
    CommitteeVoteResponse,
    ReviewAssignmentCreate,
    ReviewCommentCreate,
    ReviewCommentResponse,
    ReviewCreate,
    ReviewerCreate,
    ReviewerResponse,
    ReviewResponse,
    ReviewScoreResponse,
    RubricCreate,
    RubricResponse,
)
from app.services.common import create_notification, record_audit_log

router = APIRouter(prefix="/reviews", tags=["Reviews & Committee"])


def _serialize_review(ra: ReviewAssignment) -> ReviewResponse:
    student_user = ra.application.student.user if (ra.application and ra.application.student) else None
    reviewer_user = ra.reviewer.user if ra.reviewer else None
    return ReviewResponse(
        id=ra.id,
        application_id=ra.application_id,
        application_number=ra.application.application_number if ra.application else None,
        student_name=student_user.full_name if student_user else None,
        program_name=ra.application.program.name if (ra.application and ra.application.program) else None,
        student_gpa=ra.application.gpa_snapshot if ra.application else None,
        reviewer_id=ra.reviewer_id,
        reviewer_name=reviewer_user.full_name if reviewer_user else None,
        rubric_id=ra.rubric_id,
        status=ra.status,
        conflict_of_interest_declared=ra.conflict_of_interest_declared,
        coi_details=ra.coi_details,
        recommendation=ra.recommendation,
        weighted_total_score=ra.weighted_total_score,
        due_date=ra.due_date,
        completed_at=ra.completed_at,
        scores=[ReviewScoreResponse.model_validate(s) for s in (ra.scores or [])],
        comments=[
            ReviewCommentResponse(
                id=c.id,
                assignment_id=c.assignment_id,
                author_id=c.author_id,
                content=c.content,
                is_internal=c.is_internal,
                created_at=c.created_at,
            )
            for c in (ra.comments or [])
        ],
        created_at=ra.created_at,
    )


@router.get("/reviewers", response_model=list[ReviewerResponse])
def list_reviewers(
    db: Session = Depends(get_db),
    _staff: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER, RoleName.REVIEWER)),
) -> list[ReviewerResponse]:
    reviewers = db.query(Reviewer).options(joinedload(Reviewer.user), joinedload(Reviewer.assignments)).all()
    results = []
    for r in reviewers:
        active = sum(1 for a in r.assignments if a.status in {ReviewAssignmentStatus.ASSIGNED, ReviewAssignmentStatus.IN_PROGRESS})
        done = sum(1 for a in r.assignments if a.status == ReviewAssignmentStatus.COMPLETED)
        results.append(
            ReviewerResponse(
                id=r.id,
                user_id=r.user_id,
                full_name=r.user.full_name if r.user else None,
                email=r.user.email if r.user else None,
                department_id=r.department_id,
                title=r.title,
                expertise=list(r.expertise or []),
                max_capacity=r.max_capacity,
                is_committee_member=r.is_committee_member,
                is_available=r.is_available,
                active_assignments=active,
                completed_assignments=done,
            )
        )
    return results


@router.post("/reviewers", response_model=ReviewerResponse, status_code=status.HTTP_201_CREATED)
def create_reviewer(
    payload: ReviewerCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
) -> ReviewerResponse:
    if db.query(Reviewer).filter(Reviewer.user_id == payload.user_id).first():
        raise ConflictError("Reviewer profile already exists for this user")
    rev = Reviewer(**payload.model_dump())
    db.add(rev)
    db.commit()
    db.refresh(rev)
    user = db.query(User).filter(User.id == rev.user_id).first()
    return ReviewerResponse(
        id=rev.id,
        user_id=rev.user_id,
        full_name=user.full_name if user else None,
        email=user.email if user else None,
        department_id=rev.department_id,
        title=rev.title,
        expertise=list(rev.expertise or []),
        max_capacity=rev.max_capacity,
        is_committee_member=rev.is_committee_member,
        is_available=rev.is_available,
    )


@router.get("/rubrics", response_model=list[RubricResponse])
def list_rubrics(
    program_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> list[RubricResponse]:
    q = db.query(AdmissionRubric).filter(AdmissionRubric.is_active.is_(True))
    if program_id is not None:
        q = q.filter((AdmissionRubric.program_id == program_id) | (AdmissionRubric.program_id.is_(None)))
    return [RubricResponse.model_validate(r) for r in q.all()]


@router.post("/rubrics", response_model=RubricResponse, status_code=status.HTTP_201_CREATED)
def create_rubric(
    payload: RubricCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
) -> RubricResponse:
    rubric = AdmissionRubric(
        program_id=payload.program_id,
        name=payload.name,
        description=payload.description,
        criteria=[c.model_dump() for c in payload.criteria],
    )
    db.add(rubric)
    db.commit()
    db.refresh(rubric)
    return RubricResponse.model_validate(rubric)


@router.get("/assignments", response_model=list[ReviewResponse])
def list_assignments(
    status_filter: Optional[ReviewAssignmentStatus] = Query(None, alias="status"),
    application_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReviewResponse]:
    """List review assignments (reviewers only see their own assigned reviews)."""
    q = db.query(ReviewAssignment).options(
        joinedload(ReviewAssignment.application).joinedload(Application.student).joinedload(Student.user),
        joinedload(ReviewAssignment.application).joinedload(Application.program),
        joinedload(ReviewAssignment.reviewer).joinedload(Reviewer.user),
        joinedload(ReviewAssignment.scores),
        joinedload(ReviewAssignment.comments),
    )
    if not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER):
        if not current_user.reviewer_profile:
            raise ForbiddenError("Only reviewers or admission staff can access review assignments")
        q = q.filter(ReviewAssignment.reviewer_id == current_user.reviewer_profile.id)

    if status_filter:
        q = q.filter(ReviewAssignment.status == status_filter)
    if application_id:
        q = q.filter(ReviewAssignment.application_id == application_id)

    rows = q.order_by(ReviewAssignment.created_at.desc()).all()
    return [_serialize_review(r) for r in rows]


@router.post("/assignments", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
def assign_reviewer(
    payload: ReviewAssignmentCreate,
    staff: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
    db: Session = Depends(get_db),
) -> ReviewResponse:
    """Assign a reviewer to an application and move application to UNDER_REVIEW if appropriate."""
    app = db.query(Application).filter(Application.id == payload.application_id).first()
    if not app:
        raise NotFoundError("Application not found")
    reviewer = db.query(Reviewer).filter(Reviewer.id == payload.reviewer_id).first()
    if not reviewer:
        raise NotFoundError("Reviewer not found")
    if db.query(ReviewAssignment).filter(
        ReviewAssignment.application_id == app.id, ReviewAssignment.reviewer_id == reviewer.id
    ).first():
        raise ConflictError("Reviewer is already assigned to this application")

    ra = ReviewAssignment(
        application_id=app.id,
        reviewer_id=reviewer.id,
        rubric_id=payload.rubric_id,
        assigned_by_id=staff.id,
        due_date=payload.due_date,
        status=ReviewAssignmentStatus.ASSIGNED,
    )
    db.add(ra)
    if app.status in {ApplicationStatus.SUBMITTED, ApplicationStatus.DOCUMENT_VERIFICATION}:
        app.status = ApplicationStatus.UNDER_REVIEW
    create_notification(
        db,
        reviewer.user_id,
        f"New Review Assigned: {app.application_number}",
        "You have been assigned a new application to evaluate.",
        category="REVIEW",
        link="/reviewer",
    )
    record_audit_log(db, "REVIEW_ASSIGN", "ReviewAssignment", None, actor_id=staff.id, details={"app_id": app.id, "reviewer_id": reviewer.id})
    db.commit()
    ra = (
        db.query(ReviewAssignment)
        .options(
            joinedload(ReviewAssignment.application).joinedload(Application.student).joinedload(Student.user),
            joinedload(ReviewAssignment.application).joinedload(Application.program),
            joinedload(ReviewAssignment.reviewer).joinedload(Reviewer.user),
            joinedload(ReviewAssignment.scores),
            joinedload(ReviewAssignment.comments),
        )
        .filter(ReviewAssignment.id == ra.id)
        .one()
    )
    return _serialize_review(ra)


@router.post("/assignments/{assignment_id}/coi", response_model=ReviewResponse)
def declare_coi(
    assignment_id: int,
    payload: COIDeclarationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReviewResponse:
    ra = db.query(ReviewAssignment).filter(ReviewAssignment.id == assignment_id).first()
    if not ra:
        raise NotFoundError("Review assignment not found")
    if not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER):
        if not current_user.reviewer_profile or current_user.reviewer_profile.id != ra.reviewer_id:
            raise ForbiddenError("Only the assigned reviewer can declare conflict of interest")
    ra.conflict_of_interest_declared = payload.conflict_of_interest_declared
    ra.coi_details = payload.coi_details
    if payload.conflict_of_interest_declared:
        ra.status = ReviewAssignmentStatus.RECUSED
    db.commit()
    return list_assignments(application_id=ra.application_id, current_user=current_user, db=db)[0]


@router.post("/submit", response_model=ReviewResponse)
def submit_review(
    payload: ReviewCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReviewResponse:
    """Submit weighted rubric scores, recommendation, and comment for an assigned application."""
    ra = (
        db.query(ReviewAssignment)
        .options(joinedload(ReviewAssignment.scores), joinedload(ReviewAssignment.comments))
        .filter(ReviewAssignment.id == payload.assignment_id)
        .first()
    )
    if not ra:
        raise NotFoundError("Review assignment not found")
    if not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER):
        if not current_user.reviewer_profile or current_user.reviewer_profile.id != ra.reviewer_id:
            raise ForbiddenError("Not authorized to submit this review")
    if ra.conflict_of_interest_declared:
        raise ValidationAppError("Cannot submit review after declaring a conflict of interest")

    db.query(ReviewScore).filter(ReviewScore.assignment_id == ra.id).delete()
    total_weight = sum(s.weight for s in payload.scores) or 1.0
    weighted_pct = sum((s.score / s.max_score) * 100.0 * s.weight for s in payload.scores) / total_weight

    for s in payload.scores:
        db.add(ReviewScore(assignment_id=ra.id, **s.model_dump()))

    if payload.comment:
        db.add(
            ReviewComment(
                assignment_id=ra.id,
                author_id=current_user.id,
                content=payload.comment,
                is_internal=payload.is_internal,
            )
        )

    ra.recommendation = payload.recommendation
    ra.weighted_total_score = round(weighted_pct, 2)
    ra.status = ReviewAssignmentStatus.COMPLETED
    ra.completed_at = datetime.now(timezone.utc)
    record_audit_log(
        db, "REVIEW_SUBMIT", "ReviewAssignment", ra.id, actor_id=current_user.id, details={"score": ra.weighted_total_score, "recommendation": payload.recommendation.value}
    )
    db.commit()
    ra = (
        db.query(ReviewAssignment)
        .options(
            joinedload(ReviewAssignment.application).joinedload(Application.student).joinedload(Student.user),
            joinedload(ReviewAssignment.application).joinedload(Application.program),
            joinedload(ReviewAssignment.reviewer).joinedload(Reviewer.user),
            joinedload(ReviewAssignment.scores),
            joinedload(ReviewAssignment.comments),
        )
        .filter(ReviewAssignment.id == ra.id)
        .one()
    )
    return _serialize_review(ra)


@router.post("/assignments/{assignment_id}/comments", response_model=ReviewCommentResponse, status_code=status.HTTP_201_CREATED)
def add_review_comment(
    assignment_id: int,
    payload: ReviewCommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReviewCommentResponse:
    ra = db.query(ReviewAssignment).filter(ReviewAssignment.id == assignment_id).first()
    if not ra:
        raise NotFoundError("Review assignment not found")
    if not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER):
        if not current_user.reviewer_profile or current_user.reviewer_profile.id != ra.reviewer_id:
            raise ForbiddenError("Not authorized to comment on this review")
    comment = ReviewComment(
        assignment_id=ra.id,
        author_id=current_user.id,
        content=payload.content,
        is_internal=payload.is_internal,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return ReviewCommentResponse(
        id=comment.id,
        assignment_id=comment.assignment_id,
        author_id=comment.author_id,
        author_name=current_user.full_name,
        content=comment.content,
        is_internal=comment.is_internal,
        created_at=comment.created_at,
    )


@router.get("/committee-votes", response_model=list[CommitteeVoteResponse])
def list_committee_votes(
    application_id: int = Query(...),
    _user: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER, RoleName.REVIEWER)),
    db: Session = Depends(get_db),
) -> list[CommitteeVoteResponse]:
    votes = db.query(CommitteeVote).filter(CommitteeVote.application_id == application_id).all()
    users = {u.id: u.full_name for u in db.query(User).filter(User.id.in_([v.voter_id for v in votes])).all()} if votes else {}
    return [
        CommitteeVoteResponse(
            id=v.id,
            application_id=v.application_id,
            voter_id=v.voter_id,
            voter_name=users.get(v.voter_id),
            vote=v.vote,
            rationale=v.rationale,
            created_at=v.created_at,
        )
        for v in votes
    ]


@router.post("/committee-votes", response_model=CommitteeVoteResponse, status_code=status.HTTP_201_CREATED)
def cast_committee_vote(
    payload: CommitteeVoteCreate,
    current_user: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER, RoleName.REVIEWER)),
    db: Session = Depends(get_db),
) -> CommitteeVoteResponse:
    existing = (
        db.query(CommitteeVote)
        .filter(CommitteeVote.application_id == payload.application_id, CommitteeVote.voter_id == current_user.id)
        .first()
    )
    if existing:
        existing.vote = payload.vote
        existing.rationale = payload.rationale
        vote = existing
    else:
        vote = CommitteeVote(
            application_id=payload.application_id,
            voter_id=current_user.id,
            vote=payload.vote,
            rationale=payload.rationale,
        )
        db.add(vote)
    db.commit()
    db.refresh(vote)
    return CommitteeVoteResponse(
        id=vote.id,
        application_id=vote.application_id,
        voter_id=vote.voter_id,
        voter_name=current_user.full_name,
        vote=vote.vote,
        rationale=vote.rationale,
        created_at=vote.created_at,
    )
