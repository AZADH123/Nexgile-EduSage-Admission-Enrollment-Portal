"""Enrollment registration, deposit tracking, and tuition balance routes."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, has_any_role
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.academic import Student
from app.models.application import Application
from app.models.auth import User
from app.models.base import ApplicationStatus, DepositStatus, RoleName
from app.models.financial import FinancialAidAward, ScholarshipApplication
from app.models.review import EnrollmentRecord
from app.schemas.review import EnrollmentResponse, EnrollmentUpdate
from app.services.common import create_notification, record_audit_log

router = APIRouter(prefix="/enrollments", tags=["Enrollments"])


def _serialize_enrollment(e: EnrollmentRecord) -> EnrollmentResponse:
    app = e.application
    user = app.student.user if (app and app.student) else None
    return EnrollmentResponse(
        id=e.id,
        application_id=e.application_id,
        application_number=app.application_number if app else None,
        student_name=user.full_name if user else None,
        program_name=app.program.name if (app and app.program) else None,
        enrollment_number=e.enrollment_number,
        deposit_amount=float(e.deposit_amount),
        deposit_status=e.deposit_status,
        deposit_paid_at=e.deposit_paid_at,
        enrolled_at=e.enrolled_at,
        tuition_total=float(e.tuition_total),
        scholarship_offset=float(e.scholarship_offset),
        net_tuition_due=float(e.net_tuition_due),
        orientation_completed=e.orientation_completed,
        registration_status=e.registration_status,
        created_at=e.created_at,
    )


@router.get("", response_model=list[EnrollmentResponse])
def list_enrollments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EnrollmentResponse]:
    q = db.query(EnrollmentRecord).options(
        joinedload(EnrollmentRecord.application).joinedload(Application.student).joinedload(Student.user),
        joinedload(EnrollmentRecord.application).joinedload(Application.program),
    )
    if not has_any_role(
        current_user,
        RoleName.INSTITUTION_ADMIN,
        RoleName.ADMISSION_OFFICER,
        RoleName.FINANCIAL_AID_OFFICER,
        RoleName.COUNSELOR,
    ):
        if not current_user.student_profile:
            return []
        q = q.join(EnrollmentRecord.application).filter(Application.student_id == current_user.student_profile.id)

    rows = q.order_by(EnrollmentRecord.created_at.desc()).all()
    return [_serialize_enrollment(r) for r in rows]


@router.patch("/{enrollment_id}", response_model=EnrollmentResponse)
def update_enrollment(
    enrollment_id: int,
    payload: EnrollmentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EnrollmentResponse:
    """Update deposit payment status, orientation completion, or confirm final enrollment."""
    enr = (
        db.query(EnrollmentRecord)
        .options(
            joinedload(EnrollmentRecord.application).joinedload(Application.student).joinedload(Student.user),
            joinedload(EnrollmentRecord.application).joinedload(Application.program),
        )
        .filter(EnrollmentRecord.id == enrollment_id)
        .first()
    )
    if not enr:
        raise NotFoundError("Enrollment record not found")
    is_owner = enr.application.student.user_id == current_user.id
    is_staff = has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER, RoleName.FINANCIAL_AID_OFFICER)
    if not is_staff and not (is_owner and payload.deposit_status == DepositStatus.PAID):
        raise ForbiddenError("Not authorized to update this enrollment record")

    now = datetime.now(timezone.utc)
    if payload.deposit_status is not None:
        enr.deposit_status = payload.deposit_status
        if payload.deposit_status in {DepositStatus.PAID, DepositStatus.WAIVED}:
            enr.deposit_paid_at = now
            enr.enrolled_at = now
            enr.registration_status = "ENROLLED"
            enr.application.status = ApplicationStatus.ENROLLED
            awards = (
                db.query(FinancialAidAward)
                .join(FinancialAidAward.scholarship_application)
                .filter(ScholarshipApplication.student_id == enr.application.student_id)
                .all()
            )
            offset = sum(float(a.awarded_amount) for a in awards)
            enr.scholarship_offset = offset
            enr.net_tuition_due = max(0.0, float(enr.tuition_total) - offset)
            create_notification(
                db,
                enr.application.student.user_id,
                "Enrollment Confirmed!",
                f"Welcome aboard! Your enrollment ({enr.enrollment_number}) is now confirmed.",
                category="ENROLLMENT",
                link="/student",
            )
    if payload.orientation_completed is not None:
        enr.orientation_completed = payload.orientation_completed
    if payload.registration_status is not None and is_staff:
        enr.registration_status = payload.registration_status

    record_audit_log(db, "ENROLLMENT_UPDATE", "EnrollmentRecord", enr.id, actor_id=current_user.id)
    db.commit()
    db.refresh(enr)
    return _serialize_enrollment(enr)
