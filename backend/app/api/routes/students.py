"""Student profile and transcript/GPA management routes."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import PaginationParams, get_current_user, has_any_role, require_roles
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationAppError
from app.models.academic import Student, Transcript
from app.models.auth import User
from app.models.base import RoleName
from app.schemas.academic import (
    StudentResponse,
    StudentUpdate,
    TranscriptCreate,
    TranscriptResponse,
)
from app.schemas.common import MessageResponse, PaginatedResponse
from app.services.academic_service import (
    calculate_profile_completion,
    letter_to_grade_points,
    recalculate_student_gpa,
)
from app.services.common import build_pagination_meta

router = APIRouter(prefix="/students", tags=["Students"])


def _serialize_student(student: Student) -> StudentResponse:
    return StudentResponse(
        id=student.id,
        user_id=student.user_id,
        student_number=student.student_number,
        full_name=student.user.full_name if student.user else None,
        email=student.user.email if student.user else None,
        phone=student.user.phone if student.user else None,
        date_of_birth=student.date_of_birth,
        gender=student.gender,
        nationality=student.nationality,
        address=student.address,
        city=student.city,
        state=student.state,
        postal_code=student.postal_code,
        country=student.country,
        guardian_name=student.guardian_name,
        guardian_email=student.guardian_email,
        guardian_phone=student.guardian_phone,
        high_school_name=student.high_school_name,
        previous_institution=student.previous_institution,
        graduation_year=student.graduation_year,
        calculated_gpa=student.calculated_gpa,
        test_score_sat=student.test_score_sat,
        test_score_gre=student.test_score_gre,
        test_score_toefl=student.test_score_toefl,
        first_generation=student.first_generation,
        bio=student.bio,
        profile_completion_pct=calculate_profile_completion(student),
        created_at=student.created_at,
    )


def _check_student_access(user: User, student: Student) -> None:
    if student.user_id == user.id:
        return
    if has_any_role(
        user,
        RoleName.INSTITUTION_ADMIN,
        RoleName.ADMISSION_OFFICER,
        RoleName.COUNSELOR,
        RoleName.FINANCIAL_AID_OFFICER,
        RoleName.REVIEWER,
    ):
        return
    raise ForbiddenError("You do not have permission to access this student record")


@router.get("/me", response_model=StudentResponse)
def get_my_student_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentResponse:
    """Return the logged-in student's profile."""
    student = (
        db.query(Student)
        .options(joinedload(Student.user))
        .filter(Student.user_id == current_user.id)
        .first()
    )
    if not student:
        raise NotFoundError("No student profile associated with this account")
    return _serialize_student(student)


@router.put("/me", response_model=StudentResponse)
def update_my_student_profile(
    payload: StudentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentResponse:
    """Update the logged-in student's profile details."""
    student = db.query(Student).options(joinedload(Student.user)).filter(Student.user_id == current_user.id).first()
    if not student:
        raise NotFoundError("No student profile associated with this account")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(student, field, value)
    db.commit()
    db.refresh(student)
    return _serialize_student(student)


@router.get("", response_model=PaginatedResponse[StudentResponse])
def list_students(
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
    _staff: User = Depends(
        require_roles(
            RoleName.INSTITUTION_ADMIN,
            RoleName.ADMISSION_OFFICER,
            RoleName.COUNSELOR,
            RoleName.FINANCIAL_AID_OFFICER,
        )
    ),
) -> PaginatedResponse[StudentResponse]:
    """List students with pagination and search (staff only)."""
    query = db.query(Student).join(Student.user).options(joinedload(Student.user))
    if pagination.search:
        pat = f"%{pagination.search}%"
        query = query.filter(
            or_(
                Student.student_number.ilike(pat),
                User.first_name.ilike(pat),
                User.last_name.ilike(pat),
                User.email.ilike(pat),
            )
        )
    total = query.count()
    items = query.order_by(Student.created_at.desc()).offset(pagination.offset).limit(pagination.page_size).all()
    return PaginatedResponse(
        items=[_serialize_student(s) for s in items],
        meta=build_pagination_meta(pagination.page, pagination.page_size, total),
    )


@router.get("/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentResponse:
    student = db.query(Student).options(joinedload(Student.user)).filter(Student.id == student_id).first()
    if not student:
        raise NotFoundError("Student not found")
    _check_student_access(current_user, student)
    return _serialize_student(student)


@router.get("/{student_id}/transcripts", response_model=list[TranscriptResponse])
def list_transcripts(
    student_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TranscriptResponse]:
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise NotFoundError("Student not found")
    _check_student_access(current_user, student)
    rows = db.query(Transcript).filter(Transcript.student_id == student_id).order_by(Transcript.id.asc()).all()
    return [TranscriptResponse.model_validate(r) for r in rows]


@router.post("/{student_id}/transcripts", response_model=TranscriptResponse, status_code=status.HTTP_201_CREATED)
def add_transcript(
    student_id: int,
    payload: TranscriptCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TranscriptResponse:
    """Add a course transcript entry and automatically recalculate cumulative GPA."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise NotFoundError("Student not found")
    if student.user_id != current_user.id and not has_any_role(
        current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER
    ):
        raise ForbiddenError("Cannot modify another student's transcripts")
    try:
        points = letter_to_grade_points(payload.grade_letter)
    except ValueError as exc:
        raise ValidationAppError(str(exc)) from exc

    row = Transcript(
        student_id=student.id,
        institution_name=payload.institution_name,
        term=payload.term,
        course_name=payload.course_name,
        course_code=payload.course_code,
        credits=payload.credits,
        grade_letter=payload.grade_letter.strip().upper(),
        grade_points=points,
    )
    db.add(row)
    db.flush()
    recalculate_student_gpa(db, student)
    db.commit()
    db.refresh(row)
    return TranscriptResponse.model_validate(row)


@router.delete("/{student_id}/transcripts/{transcript_id}", response_model=MessageResponse)
def delete_transcript(
    student_id: int,
    transcript_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise NotFoundError("Student not found")
    if student.user_id != current_user.id and not has_any_role(
        current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER
    ):
        raise ForbiddenError("Cannot modify another student's transcripts")
    row = db.query(Transcript).filter(Transcript.id == transcript_id, Transcript.student_id == student_id).first()
    if not row:
        raise NotFoundError("Transcript entry not found")
    db.delete(row)
    db.flush()
    recalculate_student_gpa(db, student)
    db.commit()
    return MessageResponse(message="Transcript entry removed and GPA recalculated")
