"""Notification, AI Chat, KnowledgeDocument, and Analytics/ML schemas."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMBase


class NotificationResponse(ORMBase):
    id: int
    user_id: int
    title: str
    message: str
    category: str
    link: Optional[str] = None
    is_read: bool
    read_at: Optional[datetime] = None
    created_at: datetime


class ChatMessageRequest(BaseModel):
    conversation_id: Optional[int] = None
    message: str = Field(..., min_length=1, max_length=3000)


class ChatMessageResponse(ORMBase):
    id: int
    conversation_id: int
    sender_role: str
    content: str
    sources: list[dict[str, Any]] = Field(default_factory=list)
    confidence_score: Optional[float] = None
    escalated: bool = False
    provider: Optional[str] = None
    created_at: datetime


class ChatConversationResponse(ORMBase):
    id: int
    user_id: Optional[int] = None
    title: str
    escalated_to_counselor: bool
    escalation_reason: Optional[str] = None
    assigned_counselor_id: Optional[int] = None
    status: str
    created_at: datetime
    messages: list[ChatMessageResponse] = Field(default_factory=list)


class KnowledgeDocumentCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    category: str = Field(..., min_length=2, max_length=80)
    content: str = Field(..., min_length=10)
    source_reference: str = Field(..., min_length=2, max_length=255)
    tags: list[str] = Field(default_factory=list)


class KnowledgeDocumentResponse(ORMBase):
    id: int
    title: str
    category: str
    content: str
    source_reference: str
    tags: list[str] = Field(default_factory=list)
    is_active: bool
    created_at: datetime


class CounselorReplyRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=3000)
    resolve: bool = False


class PredictionResult(BaseModel):
    prediction_type: str
    entity_id: int
    label: str
    probability: float = Field(..., ge=0.0, le=1.0)
    risk_band: str
    explanation: list[str]
    model_name: str
    human_review_required: bool = True
