"""Campus/virtual event management, registration, QR check-in, and attendance tracking routes."""

from datetime import datetime, timezone
import secrets

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_optional_user, require_roles
from app.core.database import get_db
from app.core.exceptions import ConflictError, NotFoundError, ValidationAppError
from app.models.auth import User
from app.models.base import RoleName
from app.models.crm import Event, EventRegistration
from app.schemas.crm import (
    CheckInRequest,
    EventCreate,
    EventRegistrationCreate,
    EventRegistrationResponse,
    EventResponse,
)

router = APIRouter(prefix="/events", tags=["Events & Check-In"])


def _serialize_event(ev: Event) -> EventResponse:
    regs = ev.registrations or []
    return EventResponse(
        id=ev.id,
        title=ev.title,
        description=ev.description,
        event_type=ev.event_type,
        program_id=ev.program_id,
        campaign_id=ev.campaign_id,
        start_time=ev.start_time,
        end_time=ev.end_time,
        location=ev.location,
        virtual_link=ev.virtual_link,
        capacity=ev.capacity,
        is_published=ev.is_published,
        registration_count=len(regs),
        checked_in_count=sum(1 for r in regs if r.checked_in),
        created_at=ev.created_at,
    )


@router.get("", response_model=list[EventResponse])
def list_events(db: Session = Depends(get_db)) -> list[EventResponse]:
    events = db.query(Event).options(joinedload(Event.registrations)).order_by(Event.start_time.asc()).all()
    return [_serialize_event(e) for e in events]


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    _staff: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.RECRUITMENT_MANAGER, RoleName.ADMISSION_OFFICER)),
    db: Session = Depends(get_db),
) -> EventResponse:
    ev = Event(**payload.model_dump())
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return _serialize_event(ev)


@router.get("/{event_id}/registrations", response_model=list[EventRegistrationResponse])
def list_event_registrations(
    event_id: int,
    _staff: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.RECRUITMENT_MANAGER, RoleName.ADMISSION_OFFICER, RoleName.COUNSELOR)),
    db: Session = Depends(get_db),
) -> list[EventRegistrationResponse]:
    regs = db.query(EventRegistration).filter(EventRegistration.event_id == event_id).order_by(EventRegistration.created_at.desc()).all()
    return [EventRegistrationResponse.model_validate(r) for r in regs]


@router.post("/{event_id}/register", response_model=EventRegistrationResponse, status_code=status.HTTP_201_CREATED)
def register_for_event(
    event_id: int,
    payload: EventRegistrationCreate,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> EventRegistrationResponse:
    """Register for a campus or virtual event and receive a unique QR check-in token."""
    ev = db.query(Event).options(joinedload(Event.registrations)).filter(Event.id == event_id).first()
    if not ev:
        raise NotFoundError("Event not found")
    if len(ev.registrations) >= ev.capacity:
        raise ValidationAppError("This event has reached maximum capacity")
    email_norm = payload.attendee_email.lower()
    if db.query(EventRegistration).filter(
        EventRegistration.event_id == event_id, EventRegistration.attendee_email == email_norm
    ).first():
        raise ConflictError("This email is already registered for the event")

    reg = EventRegistration(
        event_id=event_id,
        user_id=current_user.id if current_user else None,
        attendee_name=payload.attendee_name.strip(),
        attendee_email=email_norm,
        qr_code_token=f"QR-{event_id}-{secrets.token_hex(4).upper()}",
    )
    db.add(reg)
    db.commit()
    db.refresh(reg)
    return EventRegistrationResponse.model_validate(reg)


@router.post("/{event_id}/check-in", response_model=EventRegistrationResponse)
def check_in_attendee(
    event_id: int,
    payload: CheckInRequest,
    _staff: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.RECRUITMENT_MANAGER, RoleName.ADMISSION_OFFICER, RoleName.COUNSELOR)),
    db: Session = Depends(get_db),
) -> EventRegistrationResponse:
    """Check in an attendee using their unique QR-code token."""
    reg = (
        db.query(EventRegistration)
        .filter(EventRegistration.event_id == event_id, EventRegistration.qr_code_token == payload.qr_code_token.strip())
        .first()
    )
    if not reg:
        raise NotFoundError("Registration not found for that QR token")
    reg.checked_in = True
    reg.checked_in_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(reg)
    return EventRegistrationResponse.model_validate(reg)
