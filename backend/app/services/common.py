"""Generic pagination, audit logging, and notification helpers."""

import math
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.auth import AuditLog
from app.models.engagement import Notification
from app.schemas.common import PaginationMeta


def build_pagination_meta(page: int, page_size: int, total: int) -> PaginationMeta:
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return PaginationMeta(page=page, page_size=page_size, total=total, total_pages=total_pages)


def record_audit_log(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: Any = None,
    actor_id: Optional[int] = None,
    details: Optional[dict] = None,
    notes: Optional[str] = None,
) -> AuditLog:
    """Persist an immutable audit log entry within the current DB transaction."""
    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=details,
        notes=notes,
    )
    db.add(entry)
    return entry


def create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    category: str = "SYSTEM",
    link: Optional[str] = None,
) -> Notification:
    """Queue an in-app notification for a user."""
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        category=category,
        link=link,
    )
    db.add(notif)
    return notif
