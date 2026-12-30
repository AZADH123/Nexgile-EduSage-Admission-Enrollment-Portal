"""Application CRUD, submission, fee payment, and lifecycle state-transition routes."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import PaginationParams, get_current_user, has_any_role, require_roles
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationAppError
from app.models.academic import Student
from app.models.application import Application
from app.models.auth import User
from app.models.base import ApplicationStatus, FeeStatus, RoleName
from app.models.review import ReviewAssignment
from app.schemas.application import (
    ApplicationCreate,
    ApplicationResponse,
    ApplicationStatusTransition,
    ApplicationUpdate,
    FeeUpdateRequest,
)
from app.schemas.common import PaginatedResponse
from app.services import application_service
from app.services.common import build_pagination_meta

router = APIRouter(prefix="/applications", tags=["Applications"])


def _load_application(db: Session, application_id: int) -> Application:
    app = (
        db.query(Application)
        .options(
            joinedload(Application.student).joinedload(Student.user),
            joinedload(Application.program),
            joinedload(Application.cycle),
            joinedload(Application.answers),
            joinedload(Application.documents),
        )
        .filter(Application.id == application_id)
        .first()
    )
    if not app:
        raise NotFoundError("Application not found")
    return app


def _authorize_application_read(db: Session, user: User, app: Application) -> None:
    if app.student and app.student.user_id == user.id:
        return
    if has_any_role(
        user,
        RoleName.INSTITUTION_ADMIN,
        RoleName.ADMISSION_OFFICER,
        RoleName.COUNSELOR,
        RoleName.FINANCIAL_AID_OFFICER,
    ):
        return
    if has_any_role(user, RoleName.REVIEWER) and user.reviewer_profile:
        assigned = (
            db.query(ReviewAssignment)
            .filter(
                ReviewAssignment.application_id == app.id,
                ReviewAssignment.reviewer_id == user.reviewer_profile.id,
            )
            .first()
        )
        if assigned:
            return
    raise ForbiddenError("You are not authorized to view this application")


@router.get("", response_model=PaginatedResponse[ApplicationResponse])
def list_applications(
    status_filter: Optional[ApplicationStatus] = Query(None, alias="status"),
    program_id: Optional[int] = Query(None),
    cycle_id: Optional[int] = Query(None),
    pagination: PaginationParams = Depends(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ApplicationResponse]:
    """List applications scoped by user role (students see own; reviewers see assigned; staff see all)."""
    query = db.query(Application).options(
        joinedload(Application.student).joinedload(Student.user),
        joinedload(Application.program),
        joinedload(Application.cycle),
        joinedload(Application.answers),
        joinedload(Application.documents),
    )

    is_staff = has_any_role(
        current_user,
        RoleName.INSTITUTION_ADMIN,
        RoleName.ADMISSION_OFFICER,
        RoleName.COUNSELOR,
        RoleName.FINANCIAL_AID_OFFICER,
        RoleName.RECRUITMENT_MANAGER,
    )
    if not is_staff:
        if has_any_role(current_user, RoleName.REVIEWER) and current_user.reviewer_profile:
            query = query.join(ReviewAssignment, ReviewAssignment.application_id == Application.id).filter(
                ReviewAssignment.reviewer_id == current_user.reviewer_profile.id
            )
        elif current_user.student_profile:
            query = query.filter(Application.student_id == current_user.student_profile.id)
        else:
            return PaginatedResponse(items=[], meta=build_pagination_meta(pagination.page, pagination.page_size, 0))

    if status_filter:
        query = query.filter(Application.status == status_filter)
    if program_id:
        query = query.filter(Application.program_id == program_id)
    if cycle_id:
        query = query.filter(Application.cycle_id == cycle_id)
    if pagination.search:
        pat = f"%{pagination.search}%"
        query = query.join(Application.student).join(Student.user).filter(
            or_(
                Application.application_number.ilike(pat),
                User.first_name.ilike(pat),
                User.last_name.ilike(pat),
                User.email.ilike(pat),
            )
        )

    total = query.distinct().count()
    items = query.distinct().order_by(Application.updated_at.desc()).offset(pagination.offset).limit(pagination.page_size).all()
    return PaginatedResponse(
        items=[application_service.serialize_application(a) for a in items],
        meta=build_pagination_meta(pagination.page, pagination.page_size, total),
    )


@router.post("", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    """Create a new draft application for the authenticated student."""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise ValidationAppError("Only student accounts can submit applications")
    app = application_service.create_application(db, student, payload, actor_id=current_user.id)
    app = _load_application(db, app.id)
    return application_service.serialize_application(app)


@router.get("/{application_id}", response_model=ApplicationResponse)
def get_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    app = _load_application(db, application_id)
    _authorize_application_read(db, current_user, app)
    return application_service.serialize_application(app)


@router.patch("/{application_id}", response_model=ApplicationResponse)
def update_application(
    application_id: int,
    payload: ApplicationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    app = _load_application(db, application_id)
    is_owner = app.student and app.student.user_id == current_user.id
    is_admin = has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)
    if not is_owner and not is_admin:
        raise ForbiddenError("Not authorized to edit this application")
    if is_owner and not is_admin and app.status != ApplicationStatus.DRAFT:
        raise ValidationAppError("Only DRAFT applications can be edited by students")
    application_service.update_application_draft(db, app, payload, actor_id=current_user.id)
    app = _load_application(db, application_id)
    return application_service.serialize_application(app)


@router.post("/{application_id}/submit", response_model=ApplicationResponse)
def submit_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    """Submit a draft application for admission review."""
    app = _load_application(db, application_id)
    if not (app.student and app.student.user_id == current_user.id) and not has_any_role(
        current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER
    ):
        raise ForbiddenError("Not authorized to submit this application")
    if not app.personal_statement or len(app.personal_statement.strip()) < 20:
        raise ValidationAppError("Please provide a personal statement (at least 20 characters) before submitting")
    application_service.transition_application_status(
        db, app, ApplicationStatus.SUBMITTED, actor_id=current_user.id, reason="Submitted by applicant"
    )
    app = _load_application(db, application_id)
    return application_service.serialize_application(app)


@router.post("/{application_id}/transition", response_model=ApplicationResponse)
def transition_status(
    application_id: int,
    payload: ApplicationStatusTransition,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    """Transition an application status following valid lifecycle rules."""
    app = _load_application(db, application_id)
    is_owner = app.student and app.student.user_id == current_user.id
    if is_owner and payload.status == ApplicationStatus.WITHDRAWN:
        pass
    elif not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER):
        raise ForbiddenError("Only admission officers or administrators can perform this status transition")
    application_service.transition_application_status(
        db, app, payload.status, actor_id=current_user.id, reason=payload.reason
    )
    app = _load_application(db, application_id)
    return application_service.serialize_application(app)


@router.post("/{application_id}/fee", response_model=ApplicationResponse)
def update_application_fee(
    application_id: int,
    payload: FeeUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    """Update application fee payment status (students may pay; staff may waive/refund)."""
    app = _load_application(db, application_id)
    is_owner = app.student and app.student.user_id == current_user.id
    is_staff = has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER, RoleName.FINANCIAL_AID_OFFICER)
    if not is_staff and not (is_owner and payload.fee_status == FeeStatus.PAID):
        raise ForbiddenError("Not authorized to update fee status")
    app.fee_status = payload.fee_status
    if payload.fee_status == FeeStatus.PAID:
        app.fee_paid_at = datetime.now(timezone.utc)
    db.commit()
    app = _load_application(db, application_id)
    return application_service.serialize_application(app)
