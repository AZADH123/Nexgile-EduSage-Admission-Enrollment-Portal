"""Document upload, download, OCR extraction, and verification routes."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, has_any_role, require_roles
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError
from app.integrations.providers import get_ocr_provider, resolve_storage_path, save_upload_file
from app.models.application import Application, Document, DocumentVerification
from app.models.auth import User
from app.models.base import DocumentType, RoleName, VerificationStatus
from app.schemas.application import DocumentResponse, DocumentVerificationRequest
from app.services.common import create_notification, record_audit_log

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    application_id: Optional[int] = Query(None),
    verification_status: Optional[VerificationStatus] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DocumentResponse]:
    """List documents (students see their own; staff see all or filtered)."""
    query = db.query(Document).options(joinedload(Document.verifications), joinedload(Document.application))
    is_staff = has_any_role(
        current_user,
        RoleName.INSTITUTION_ADMIN,
        RoleName.ADMISSION_OFFICER,
        RoleName.REVIEWER,
        RoleName.FINANCIAL_AID_OFFICER,
    )
    if not is_staff:
        if not current_user.student_profile:
            return []
        query = query.join(Document.application).filter(Application.student_id == current_user.student_profile.id)

    if application_id is not None:
        query = query.filter(Document.application_id == application_id)
    if verification_status is not None:
        query = query.filter(Document.verification_status == verification_status)

    docs = query.order_by(Document.created_at.desc()).all()
    return [DocumentResponse.model_validate(d) for d in docs]


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    application_id: int = Form(...),
    document_type: DocumentType = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    """Upload a document to persistent local storage and run OCR extraction."""
    app = db.query(Application).options(joinedload(Application.student)).filter(Application.id == application_id).first()
    if not app:
        raise NotFoundError("Application not found")
    is_owner = app.student and app.student.user_id == current_user.id
    if not is_owner and not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER):
        raise ForbiddenError("Not authorized to upload documents for this application")

    relative_path, size_bytes = await save_upload_file(file, subdir=f"app_{application_id}")
    full_path = resolve_storage_path(relative_path)
    ocr_text = get_ocr_provider().extract_text(full_path, document_type.value)

    doc = Document(
        application_id=application_id,
        uploaded_by_id=current_user.id,
        document_type=document_type,
        original_filename=file.filename or "upload.bin",
        stored_path=relative_path,
        mime_type=file.content_type or "application/octet-stream",
        file_size_bytes=size_bytes,
        verification_status=VerificationStatus.PENDING,
        ocr_extracted_text=ocr_text,
    )
    db.add(doc)
    record_audit_log(
        db,
        "DOCUMENT_UPLOAD",
        "Document",
        None,
        actor_id=current_user.id,
        details={"application_id": application_id, "document_type": document_type.value, "filename": doc.original_filename},
    )
    db.commit()
    db.refresh(doc)
    return DocumentResponse.model_validate(doc)


@router.get("/{document_id}/download")
def download_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    """Download a persisted document with ownership/role checks."""
    doc = db.query(Document).options(joinedload(Document.application).joinedload(Application.student)).filter(Document.id == document_id).first()
    if not doc:
        raise NotFoundError("Document not found")
    is_owner = doc.application.student and doc.application.student.user_id == current_user.id
    if not is_owner and not has_any_role(
        current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER, RoleName.REVIEWER, RoleName.FINANCIAL_AID_OFFICER
    ):
        raise ForbiddenError("Not authorized to download this document")
    file_path = resolve_storage_path(doc.stored_path)
    if not file_path.exists():
        raise NotFoundError("Stored file is missing on disk")
    return FileResponse(path=file_path, filename=doc.original_filename, media_type=doc.mime_type)


@router.post("/{document_id}/verify", response_model=DocumentResponse)
def verify_document(
    document_id: int,
    payload: DocumentVerificationRequest,
    staff: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER, RoleName.FINANCIAL_AID_OFFICER)),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    """Verify, reject, or request resubmission of an uploaded document."""
    doc = (
        db.query(Document)
        .options(joinedload(Document.application).joinedload(Application.student), joinedload(Document.verifications))
        .filter(Document.id == document_id)
        .first()
    )
    if not doc:
        raise NotFoundError("Document not found")
    doc.verification_status = payload.status
    db.add(
        DocumentVerification(
            document_id=doc.id,
            verified_by_id=staff.id,
            status=payload.status,
            notes=payload.notes,
            verified_at=datetime.now(timezone.utc),
        )
    )
    if doc.application and doc.application.student:
        create_notification(
            db,
            doc.application.student.user_id,
            f"Document {payload.status.value}: {doc.document_type.value}",
            payload.notes or f"Your document '{doc.original_filename}' was marked {payload.status.value}.",
            category="DOCUMENT",
            link=f"/student/applications/{doc.application_id}",
        )
    record_audit_log(db, "DOCUMENT_VERIFY", "Document", doc.id, actor_id=staff.id, details={"status": payload.status.value})
    db.commit()
    db.refresh(doc)
    return DocumentResponse.model_validate(doc)


@router.post("/presign-upload")
def presign_s3_upload(
    application_id: int = Form(...),
    filename: str = Form(...),
    content_type: str = Form("application/pdf"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Issue a short-lived Amazon S3 presigned PUT URL (private SSE-encrypted bucket)."""
    from app.core.config import settings
    from app.core.exceptions import ValidationAppError
    from app.integrations.s3_storage import get_s3_storage

    if settings.storage_provider.lower() != "s3":
        raise ValidationAppError("Presigned S3 uploads require STORAGE_PROVIDER=s3 and S3_BUCKET_NAME.")
    app = db.query(Application).options(joinedload(Application.student)).filter(Application.id == application_id).first()
    if not app:
        raise NotFoundError("Application not found")
    is_owner = app.student and app.student.user_id == current_user.id
    if not is_owner and not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER):
        raise ForbiddenError("Not authorized to upload documents for this application")
    return get_s3_storage().generate_presigned_upload_url(application_id, filename, content_type)


@router.get("/{document_id}/presign-download")
def presign_s3_download(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Issue a short-lived Amazon S3 presigned GET URL with ownership/RBAC enforcement."""
    from app.core.config import settings
    from app.core.exceptions import ValidationAppError
    from app.integrations.s3_storage import get_s3_storage

    if settings.storage_provider.lower() != "s3":
        raise ValidationAppError("Presigned S3 downloads require STORAGE_PROVIDER=s3 and S3_BUCKET_NAME.")
    doc = db.query(Document).options(joinedload(Document.application).joinedload(Application.student)).filter(Document.id == document_id).first()
    if not doc:
        raise NotFoundError("Document not found")
    is_owner = doc.application.student and doc.application.student.user_id == current_user.id
    if not is_owner and not has_any_role(
        current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER, RoleName.REVIEWER, RoleName.FINANCIAL_AID_OFFICER
    ):
        raise ForbiddenError("Not authorized to download this document")
    url = get_s3_storage().generate_presigned_download_url(doc.stored_path, filename=doc.original_filename)
    return {"document_id": doc.id, "download_url": url, "expires_in": settings.s3_presign_expiration_seconds}
