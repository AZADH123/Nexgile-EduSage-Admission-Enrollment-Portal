"""Scholarship catalog and student scholarship application routes."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, has_any_role, require_roles
from app.core.database import get_db
from app.core.exceptions import ConflictError, NotFoundError, ValidationAppError
from app.models.academic import Student
from app.models.auth import User
from app.models.base import RoleName, ScholarshipApplicationStatus
from app.models.financial import Scholarship, ScholarshipApplication
from app.schemas.financial import (
    FinancialAidResponse,
    ScholarshipApplicationCreate,
    ScholarshipApplicationResponse,
    ScholarshipCreate,
    ScholarshipResponse,
)

router = APIRouter(prefix="/scholarships", tags=["Scholarships"])


def _serialize_scholarship(s: Scholarship) -> ScholarshipResponse:
    apps = s.applications or []
    awards = [a.award for a in apps if a.award]
    return ScholarshipResponse(
        id=s.id,
        name=s.name,
        code=s.code,
        category=s.category,
        description=s.description,
        amount=float(s.amount),
        total_budget=float(s.total_budget),
        max_awards=s.max_awards,
        min_gpa=s.min_gpa,
        eligibility_criteria=dict(s.eligibility_criteria or {}),
        deadline=s.deadline,
        program_id=s.program_id,
        is_active=s.is_active,
        application_count=len(apps),
        awarded_count=len(awards),
        total_awarded=sum(float(a.awarded_amount) for a in awards),
        created_at=s.created_at,
    )


def serialize_scholarship_app(sa: ScholarshipApplication) -> ScholarshipApplicationResponse:
    student_user = sa.student.user if (sa.student and sa.student.user) else None
    award_resp = None
    if sa.award:
        award_resp = FinancialAidResponse(
            id=sa.award.id,
            scholarship_application_id=sa.award.scholarship_application_id,
            scholarship_name=sa.scholarship.name if sa.scholarship else None,
            student_name=student_user.full_name if student_user else None,
            awarded_amount=float(sa.award.awarded_amount),
            award_type=sa.award.award_type,
            awarded_by_id=sa.award.awarded_by_id,
            awarded_at=sa.award.awarded_at,
            status=sa.award.status,
            disbursement_term=sa.award.disbursement_term,
            notes=sa.award.notes,
        )
    return ScholarshipApplicationResponse(
        id=sa.id,
        scholarship_id=sa.scholarship_id,
        scholarship_name=sa.scholarship.name if sa.scholarship else None,
        scholarship_amount=float(sa.scholarship.amount) if sa.scholarship else None,
        student_id=sa.student_id,
        student_name=student_user.full_name if student_user else None,
        student_gpa=sa.student.calculated_gpa if sa.student else None,
        admission_application_id=sa.admission_application_id,
        essay=sa.essay,
        household_income=float(sa.household_income) if sa.household_income is not None else None,
        financial_need_verified=sa.financial_need_verified,
        status=sa.status,
        appeal_reason=sa.appeal_reason,
        verification_notes=sa.verification_notes,
        submitted_at=sa.submitted_at,
        award=award_resp,
        created_at=sa.created_at,
    )


@router.get("", response_model=list[ScholarshipResponse])
def list_scholarships(db: Session = Depends(get_db)) -> list[ScholarshipResponse]:
    rows = (
        db.query(Scholarship)
        .options(joinedload(Scholarship.applications).joinedload(ScholarshipApplication.award))
        .order_by(Scholarship.amount.desc())
        .all()
    )
    return [_serialize_scholarship(s) for s in rows]


@router.post("", response_model=ScholarshipResponse, status_code=status.HTTP_201_CREATED)
def create_scholarship(
    payload: ScholarshipCreate,
    _staff: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.FINANCIAL_AID_OFFICER)),
    db: Session = Depends(get_db),
) -> ScholarshipResponse:
    if db.query(Scholarship).filter((Scholarship.code == payload.code) | (Scholarship.name == payload.name)).first():
        raise ConflictError("Scholarship with that name or code already exists")
    s = Scholarship(**payload.model_dump())
    db.add(s)
    db.commit()
    db.refresh(s)
    return _serialize_scholarship(s)


@router.get("/applications", response_model=list[ScholarshipApplicationResponse])
def list_scholarship_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ScholarshipApplicationResponse]:
    q = db.query(ScholarshipApplication).options(
        joinedload(ScholarshipApplication.scholarship),
        joinedload(ScholarshipApplication.student).joinedload(Student.user),
        joinedload(ScholarshipApplication.award),
    )
    if not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.FINANCIAL_AID_OFFICER, RoleName.ADMISSION_OFFICER):
        if not current_user.student_profile:
            return []
        q = q.filter(ScholarshipApplication.student_id == current_user.student_profile.id)
    rows = q.order_by(ScholarshipApplication.created_at.desc()).all()
    return [serialize_scholarship_app(r) for r in rows]


@router.post("/applications", response_model=ScholarshipApplicationResponse, status_code=status.HTTP_201_CREATED)
def apply_for_scholarship(
    payload: ScholarshipApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScholarshipApplicationResponse:
    student = db.query(Student).options(joinedload(Student.user)).filter(Student.user_id == current_user.id).first()
    if not student:
        raise ValidationAppError("Only student accounts can apply for scholarships")
    schol = db.query(Scholarship).filter(Scholarship.id == payload.scholarship_id, Scholarship.is_active.is_(True)).first()
    if not schol:
        raise NotFoundError("Scholarship not found or inactive")
    if db.query(ScholarshipApplication).filter(
        ScholarshipApplication.scholarship_id == schol.id, ScholarshipApplication.student_id == student.id
    ).first():
        raise ConflictError("You have already applied for this scholarship")

    sa = ScholarshipApplication(
        scholarship_id=schol.id,
        student_id=student.id,
        admission_application_id=payload.admission_application_id,
        essay=payload.essay,
        household_income=payload.household_income,
        status=ScholarshipApplicationStatus.SUBMITTED,
        submitted_at=datetime.now(timezone.utc),
    )
    db.add(sa)
    db.commit()
    sa = (
        db.query(ScholarshipApplication)
        .options(
            joinedload(ScholarshipApplication.scholarship),
            joinedload(ScholarshipApplication.student).joinedload(Student.user),
            joinedload(ScholarshipApplication.award),
        )
        .filter(ScholarshipApplication.id == sa.id)
        .one()
    )
    return serialize_scholarship_app(sa)
