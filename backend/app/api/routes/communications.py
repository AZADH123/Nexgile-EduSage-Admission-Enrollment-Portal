"""Communications log, Email/SMS dispatch, and parent/counselor messaging routes."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, has_any_role, require_roles
from app.core.database import get_db
from app.integrations.providers import get_email_provider, get_sms_provider
from app.models.auth import User
from app.models.base import CommunicationChannel, RoleName
from app.models.crm import Communication, Lead
from app.schemas.crm import CommunicationCreate, CommunicationResponse
from app.services.common import create_notification

router = APIRouter(prefix="/communications", tags=["Communications"])


@router.get("", response_model=list[CommunicationResponse])
def list_communications(
    lead_id: Optional[int] = Query(None),
    student_user_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CommunicationResponse]:
    q = db.query(Communication)
    is_staff = has_any_role(
        current_user,
        RoleName.INSTITUTION_ADMIN,
        RoleName.ADMISSION_OFFICER,
        RoleName.COUNSELOR,
        RoleName.RECRUITMENT_MANAGER,
    )
    if not is_staff:
        q = q.filter(Communication.student_user_id == current_user.id)
    if lead_id is not None:
        q = q.filter(Communication.lead_id == lead_id)
    if student_user_id is not None and is_staff:
        q = q.filter(Communication.student_user_id == student_user_id)

    rows = q.order_by(Communication.sent_at.desc()).limit(100).all()
    user_map = {u.id: u.full_name for u in db.query(User).all()}
    return [
        CommunicationResponse(
            id=r.id,
            lead_id=r.lead_id,
            student_user_id=r.student_user_id,
            sender_id=r.sender_id,
            sender_name=user_map.get(r.sender_id) if r.sender_id else "System",
            channel=r.channel,
            direction=r.direction,
            recipient_email=r.recipient_email,
            recipient_phone=r.recipient_phone,
            recipient_type=r.recipient_type,
            subject=r.subject,
            body=r.body,
            delivery_status=r.delivery_status,
            provider=r.provider,
            sent_at=r.sent_at,
        )
        for r in rows
    ]


@router.post("", response_model=CommunicationResponse, status_code=status.HTTP_201_CREATED)
def send_communication(
    payload: CommunicationCreate,
    sender: User = Depends(
        require_roles(
            RoleName.INSTITUTION_ADMIN,
            RoleName.ADMISSION_OFFICER,
            RoleName.COUNSELOR,
            RoleName.RECRUITMENT_MANAGER,
            RoleName.FINANCIAL_AID_OFFICER,
        )
    ),
    db: Session = Depends(get_db),
) -> CommunicationResponse:
    """Dispatch an email/SMS/in-app message via interchangeable provider and log it."""
    delivery = {"provider": "portal", "status": "SENT"}
    if payload.channel == CommunicationChannel.EMAIL:
        delivery = get_email_provider().send(
            payload.recipient_email or "unknown@example.com", payload.subject or "Nexgile-EduSage Update", payload.body
        )
    elif payload.channel == CommunicationChannel.SMS:
        delivery = get_sms_provider().send(payload.recipient_phone or "unknown", "", payload.body)

    if payload.lead_id:
        lead = db.query(Lead).filter(Lead.id == payload.lead_id).first()
        if lead:
            lead.engagement_count += 1
            lead.lead_score = min(100.0, lead.lead_score + 2.0)

    if payload.student_user_id:
        create_notification(
            db,
            payload.student_user_id,
            payload.subject or f"New {payload.channel.value} Message",
            payload.body[:240],
            category="MESSAGE",
            link="/student",
        )

    comm = Communication(
        lead_id=payload.lead_id,
        student_user_id=payload.student_user_id,
        sender_id=sender.id,
        channel=payload.channel,
        direction="OUTBOUND",
        recipient_email=str(payload.recipient_email) if payload.recipient_email else None,
        recipient_phone=payload.recipient_phone,
        recipient_type=payload.recipient_type,
        subject=payload.subject,
        body=payload.body,
        delivery_status=delivery["status"],
        provider=delivery["provider"],
        sent_at=datetime.now(timezone.utc),
    )
    db.add(comm)
    db.commit()
    db.refresh(comm)
    return CommunicationResponse(
        id=comm.id,
        lead_id=comm.lead_id,
        student_user_id=comm.student_user_id,
        sender_id=comm.sender_id,
        sender_name=sender.full_name,
        channel=comm.channel,
        direction=comm.direction,
        recipient_email=comm.recipient_email,
        recipient_phone=comm.recipient_phone,
        recipient_type=comm.recipient_type,
        subject=comm.subject,
        body=comm.body,
        delivery_status=comm.delivery_status,
        provider=comm.provider,
        sent_at=comm.sent_at,
    )
