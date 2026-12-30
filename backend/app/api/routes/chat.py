"""AI Admissions Assistant (RAG chatbot), knowledge base, and counselor escalation routes."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, get_optional_user, has_any_role, require_roles
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.auth import User
from app.models.base import RoleName
from app.models.engagement import ChatConversation, ChatMessage, KnowledgeDocument
from app.schemas.engagement import (
    ChatConversationResponse,
    ChatMessageRequest,
    ChatMessageResponse,
    CounselorReplyRequest,
    KnowledgeDocumentCreate,
    KnowledgeDocumentResponse,
)
from app.services.rag_service import answer_admission_query

router = APIRouter(prefix="/chat", tags=["AI Assistant & RAG"])


@router.get("/conversations", response_model=list[ChatConversationResponse])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChatConversationResponse]:
    q = db.query(ChatConversation).options(joinedload(ChatConversation.messages))
    if not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER, RoleName.COUNSELOR):
        q = q.filter(ChatConversation.user_id == current_user.id)
    convs = q.order_by(ChatConversation.updated_at.desc()).limit(30).all()
    return [ChatConversationResponse.model_validate(c) for c in convs]


@router.post("/ask", response_model=ChatMessageResponse)
def ask_assistant(
    payload: ChatMessageRequest,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> ChatMessageResponse:
    """Send a question to the RAG-powered admissions assistant."""
    if payload.conversation_id:
        conv = db.query(ChatConversation).filter(ChatConversation.id == payload.conversation_id).first()
        if not conv:
            raise NotFoundError("Conversation not found")
        if conv.user_id and current_user and conv.user_id != current_user.id and not has_any_role(
            current_user, RoleName.INSTITUTION_ADMIN, RoleName.COUNSELOR, RoleName.ADMISSION_OFFICER
        ):
            raise ForbiddenError("Not authorized to post to this conversation")
    else:
        title = payload.message[:60] + ("..." if len(payload.message) > 60 else "")
        conv = ChatConversation(user_id=current_user.id if current_user else None, title=title)
        db.add(conv)
        db.flush()

    db.add(ChatMessage(conversation_id=conv.id, sender_role="user", content=payload.message))
    rag_res = answer_admission_query(db, payload.message, user=current_user)

    if rag_res["escalated"]:
        conv.escalated_to_counselor = True
        conv.escalation_reason = rag_res["escalation_reason"]
        conv.status = "ESCALATED"

    bot_msg = ChatMessage(
        conversation_id=conv.id,
        sender_role="assistant",
        content=rag_res["answer"],
        sources=rag_res["sources"],
        confidence_score=rag_res["confidence_score"],
        escalated=rag_res["escalated"],
        provider=rag_res["provider"],
    )
    db.add(bot_msg)
    db.commit()
    db.refresh(bot_msg)
    return ChatMessageResponse.model_validate(bot_msg)


@router.post("/conversations/{conversation_id}/counselor-reply", response_model=ChatMessageResponse)
def counselor_reply(
    conversation_id: int,
    payload: CounselorReplyRequest,
    counselor: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER, RoleName.COUNSELOR)),
    db: Session = Depends(get_db),
) -> ChatMessageResponse:
    """Allow a human counselor to reply to an escalated student conversation."""
    conv = db.query(ChatConversation).filter(ChatConversation.id == conversation_id).first()
    if not conv:
        raise NotFoundError("Conversation not found")
    conv.assigned_counselor_id = counselor.id
    if payload.resolve:
        conv.status = "RESOLVED"
        conv.escalated_to_counselor = False
    msg = ChatMessage(
        conversation_id=conv.id,
        sender_role="counselor",
        content=payload.message,
        provider=f"human:{counselor.full_name}",
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return ChatMessageResponse.model_validate(msg)


@router.get("/knowledge", response_model=list[KnowledgeDocumentResponse])
def list_knowledge_docs(db: Session = Depends(get_db)) -> list[KnowledgeDocumentResponse]:
    docs = db.query(KnowledgeDocument).order_by(KnowledgeDocument.category.asc(), KnowledgeDocument.title.asc()).all()
    return [KnowledgeDocumentResponse.model_validate(d) for d in docs]


@router.post("/knowledge", response_model=KnowledgeDocumentResponse, status_code=status.HTTP_201_CREATED)
def add_knowledge_doc(
    payload: KnowledgeDocumentCreate,
    _admin: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
    db: Session = Depends(get_db),
) -> KnowledgeDocumentResponse:
    doc = KnowledgeDocument(**payload.model_dump())
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return KnowledgeDocumentResponse.model_validate(doc)
