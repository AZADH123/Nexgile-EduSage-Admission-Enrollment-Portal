"""Financial aid verification, award management, appeals, and tuition projections."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, has_any_role, require_roles
from app.api.routes.scholarships import serialize_scholarship_app
from app.core.database import get_db
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.academic import Program, Student
from app.models.auth import User
from app.models.base import RoleName, ScholarshipApplicationStatus
from app.models.financial import FinancialAidAward, Scholarship, ScholarshipApplication
from app.models.review import EnrollmentRecord
from app.schemas.financial import (
    FinancialAidAppealRequest,
    FinancialAidAwardCreate,
    FinancialAidResponse,
    ScholarshipApplicationResponse,
    ScholarshipVerifyRequest,
)
from app.services.common import create_notification, record_audit_log

router = APIRouter(prefix="/financial-aid", tags=["Financial Aid"])


@router.get("/summary")
def get_financial_aid_summary(
    _staff: User = Depends(
        require_roles(RoleName.INSTITUTION_ADMIN, RoleName.FINANCIAL_AID_OFFICER, RoleName.ADMISSION_OFFICER)
    ),
    db: Session = Depends(get_db),
) -> dict:
    """Financial aid dashboard summary and tuition projection metrics."""
    total_budget = float(db.query(func.coalesce(func.sum(Scholarship.total_budget), 0)).scalar() or 0)
    total_awarded = float(db.query(func.coalesce(func.sum(FinancialAidAward.awarded_amount), 0)).scalar() or 0)
    pending_verifications = (
        db.query(func.count(ScholarshipApplication.id))
        .filter(ScholarshipApplication.status.in_([ScholarshipApplicationStatus.SUBMITTED, ScholarshipApplicationStatus.UNDER_VERIFICATION]))
        .scalar()
        or 0
    )
    total_apps = db.query(func.count(ScholarshipApplication.id)).scalar() or 0
    awards_count = db.query(func.count(FinancialAidAward.id)).scalar() or 0

    projected_tuition = float(db.query(func.coalesce(func.sum(EnrollmentRecord.tuition_total), 0)).scalar() or 0)
    if projected_tuition == 0:
        projected_tuition = float(db.query(func.coalesce(func.sum(Program.tuition_fee), 0)).scalar() or 0) * 10
    net_tuition_projection = max(0.0, projected_tuition - total_awarded)

    by_category = [
        {"category": cat, "amount": float(amt or 0)}
        for cat, amt in db.query(Scholarship.category, func.sum(FinancialAidAward.awarded_amount))
        .join(ScholarshipApplication, ScholarshipApplication.scholarship_id == Scholarship.id)
        .join(FinancialAidAward, FinancialAidAward.scholarship_application_id == ScholarshipApplication.id)
        .group_by(Scholarship.category)
        .all()
    ]
    return {
        "total_budget": total_budget,
        "total_awarded": total_awarded,
        "remaining_budget": max(0.0, total_budget - total_awarded),
        "total_applications": total_apps,
        "pending_verifications": pending_verifications,
        "awards_count": awards_count,
        "gross_tuition_projection": projected_tuition,
        "net_tuition_projection": net_tuition_projection,
        "distribution_by_category": by_category,
    }


@router.get("/awards", response_model=list[FinancialAidResponse])
def list_awards(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FinancialAidResponse]:
    q = db.query(FinancialAidAward).options(
        joinedload(FinancialAidAward.scholarship_application).joinedload(ScholarshipApplication.scholarship),
        joinedload(FinancialAidAward.scholarship_application).joinedload(ScholarshipApplication.student).joinedload(Student.user),
    )
    if not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.FINANCIAL_AID_OFFICER, RoleName.ADMISSION_OFFICER):
        if not current_user.student_profile:
            return []
        q = q.join(FinancialAidAward.scholarship_application).filter(
            ScholarshipApplication.student_id == current_user.student_profile.id
        )
    awards = q.order_by(FinancialAidAward.awarded_at.desc()).all()
    return [
        FinancialAidResponse(
            id=a.id,
            scholarship_application_id=a.scholarship_application_id,
            scholarship_name=a.scholarship_application.scholarship.name if a.scholarship_application.scholarship else None,
            student_name=a.scholarship_application.student.user.full_name if a.scholarship_application.student else None,
            awarded_amount=float(a.awarded_amount),
            award_type=a.award_type,
            awarded_by_id=a.awarded_by_id,
            awarded_at=a.awarded_at,
            status=a.status,
            disbursement_term=a.disbursement_term,
            notes=a.notes,
        )
        for a in awards
    ]


@router.post("/applications/{application_id}/verify", response_model=ScholarshipApplicationResponse)
def verify_scholarship_application(
    application_id: int,
    payload: ScholarshipVerifyRequest,
    officer: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.FINANCIAL_AID_OFFICER)),
    db: Session = Depends(get_db),
) -> ScholarshipApplicationResponse:
    sa = (
        db.query(ScholarshipApplication)
        .options(joinedload(ScholarshipApplication.scholarship), joinedload(ScholarshipApplication.student).joinedload(Student.user), joinedload(ScholarshipApplication.award))
        .filter(ScholarshipApplication.id == application_id)
        .first()
    )
    if not sa:
        raise NotFoundError("Scholarship application not found")
    sa.financial_need_verified = payload.financial_need_verified
    sa.status = payload.status
    sa.verification_notes = payload.verification_notes
    sa.verified_by_id = officer.id
    record_audit_log(db, "SCHOLARSHIP_VERIFY", "ScholarshipApplication", sa.id, actor_id=officer.id, details={"status": payload.status.value})
    db.commit()
    db.refresh(sa)
    return serialize_scholarship_app(sa)


@router.post("/awards", response_model=FinancialAidResponse, status_code=status.HTTP_201_CREATED)
def issue_award(
    payload: FinancialAidAwardCreate,
    officer: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.FINANCIAL_AID_OFFICER)),
    db: Session = Depends(get_db),
) -> FinancialAidResponse:
    sa = (
        db.query(ScholarshipApplication)
        .options(joinedload(ScholarshipApplication.scholarship), joinedload(ScholarshipApplication.student).joinedload(Student.user), joinedload(ScholarshipApplication.award))
        .filter(ScholarshipApplication.id == payload.scholarship_application_id)
        .first()
    )
    if not sa:
        raise NotFoundError("Scholarship application not found")
    if sa.award:
        raise ConflictError("An award has already been issued for this scholarship application")

    award = FinancialAidAward(
        scholarship_application_id=sa.id,
        awarded_amount=payload.awarded_amount,
        award_type=payload.award_type,
        awarded_by_id=officer.id,
        awarded_at=datetime.now(timezone.utc),
        status="OFFERED",
        disbursement_term=payload.disbursement_term,
        notes=payload.notes,
    )
    db.add(award)
    sa.status = ScholarshipApplicationStatus.APPROVED
    sa.financial_need_verified = True
    sa.verified_by_id = officer.id
    if sa.student and sa.student.user_id:
        create_notification(
            db,
            sa.student.user_id,
            f"Financial Aid Awarded: ${payload.awarded_amount:,.2f}",
            f"Congratulations! You have been awarded {sa.scholarship.name}.",
            category="FINANCIAL_AID",
            link="/student/scholarships",
        )
    record_audit_log(db, "FINANCIAL_AID_AWARD", "FinancialAidAward", None, actor_id=officer.id, details={"amount": payload.awarded_amount})
    db.commit()
    db.refresh(award)
    return FinancialAidResponse(
        id=award.id,
        scholarship_application_id=award.scholarship_application_id,
        scholarship_name=sa.scholarship.name if sa.scholarship else None,
        student_name=sa.student.user.full_name if sa.student else None,
        awarded_amount=float(award.awarded_amount),
        award_type=award.award_type,
        awarded_by_id=award.awarded_by_id,
        awarded_at=award.awarded_at,
        status=award.status,
        disbursement_term=award.disbursement_term,
        notes=award.notes,
    )


@router.post("/applications/{application_id}/appeal", response_model=ScholarshipApplicationResponse)
def appeal_financial_aid(
    application_id: int,
    payload: FinancialAidAppealRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScholarshipApplicationResponse:
    sa = (
        db.query(ScholarshipApplication)
        .options(joinedload(ScholarshipApplication.scholarship), joinedload(ScholarshipApplication.student).joinedload(Student.user), joinedload(ScholarshipApplication.award))
        .filter(ScholarshipApplication.id == application_id)
        .first()
    )
    if not sa:
        raise NotFoundError("Scholarship application not found")
    if sa.student.user_id != current_user.id:
        raise ForbiddenError("Not authorized to appeal this scholarship application")
    sa.appeal_reason = payload.appeal_reason
    sa.status = ScholarshipApplicationStatus.APPEALED
    db.commit()
    db.refresh(sa)
    return serialize_scholarship_app(sa)
