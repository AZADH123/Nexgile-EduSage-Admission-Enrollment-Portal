"""Appointment scheduling routes for students, leads, and counselors."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, has_any_role
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.auth import User
from app.models.base import RoleName
from app.models.crm import Appointment
from app.schemas.crm import AppointmentCreate, AppointmentResponse, AppointmentUpdate
from app.services.common import create_notification

router = APIRouter(prefix="/appointments", tags=["Appointments"])


def _serialize_appointment(a: Appointment, user_map: dict[int, str]) -> AppointmentResponse:
    return AppointmentResponse(
        id=a.id,
        student_user_id=a.student_user_id,
        student_name=user_map.get(a.student_user_id) if a.student_user_id else None,
        lead_id=a.lead_id,
        counselor_id=a.counselor_id,
        counselor_name=user_map.get(a.counselor_id),
        title=a.title,
        appointment_type=a.appointment_type,
        scheduled_at=a.scheduled_at,
        duration_minutes=a.duration_minutes,
        meeting_link=a.meeting_link,
        location=a.location,
        status=a.status,
        notes=a.notes,
        created_at=a.created_at,
    )


@router.get("/counselors")
def list_counselors(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> list[dict]:
    """Return available counselors so students can book appointments."""
    users = db.query(User).filter(User.is_active.is_(True)).all()
    return [
        {"id": u.id, "full_name": u.full_name, "email": u.email}
        for u in users
        if RoleName.COUNSELOR.value in u.role_names or RoleName.ADMISSION_OFFICER.value in u.role_names
    ]


@router.get("", response_model=list[AppointmentResponse])
def list_appointments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AppointmentResponse]:
    q = db.query(Appointment)
    if not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER):
        q = q.filter(
            (Appointment.student_user_id == current_user.id) | (Appointment.counselor_id == current_user.id)
        )
    rows = q.order_by(Appointment.scheduled_at.asc()).all()
    user_map = {u.id: u.full_name for u in db.query(User).all()}
    return [_serialize_appointment(a, user_map) for a in rows]


@router.post("", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
def create_appointment(
    payload: AppointmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    student_uid = payload.student_user_id
    if not student_uid and has_any_role(current_user, RoleName.STUDENT):
        student_uid = current_user.id
    appt = Appointment(
        student_user_id=student_uid,
        lead_id=payload.lead_id,
        counselor_id=payload.counselor_id,
        title=payload.title,
        appointment_type=payload.appointment_type,
        scheduled_at=payload.scheduled_at,
        duration_minutes=payload.duration_minutes,
        meeting_link=payload.meeting_link,
        location=payload.location,
        notes=payload.notes,
    )
    db.add(appt)
    create_notification(
        db,
        payload.counselor_id,
        f"New Appointment: {payload.title}",
        f"Scheduled for {payload.scheduled_at.strftime('%Y-%m-%d %H:%M UTC')}.",
        category="APPOINTMENT",
        link="/counselor",
    )
    if student_uid and student_uid != current_user.id:
        create_notification(
            db,
            student_uid,
            f"Appointment Scheduled: {payload.title}",
            f"Scheduled for {payload.scheduled_at.strftime('%Y-%m-%d %H:%M UTC')}.",
            category="APPOINTMENT",
            link="/student/events",
        )
    db.commit()
    db.refresh(appt)
    user_map = {u.id: u.full_name for u in db.query(User).all()}
    return _serialize_appointment(appt, user_map)


@router.patch("/{appointment_id}", response_model=AppointmentResponse)
def update_appointment(
    appointment_id: int,
    payload: AppointmentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise NotFoundError("Appointment not found")
    if (
        appt.student_user_id != current_user.id
        and appt.counselor_id != current_user.id
        and not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)
    ):
        raise ForbiddenError("Not authorized to update this appointment")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(appt, k, v)
    db.commit()
    db.refresh(appt)
    user_map = {u.id: u.full_name for u in db.query(User).all()}
    return _serialize_appointment(appt, user_map)
