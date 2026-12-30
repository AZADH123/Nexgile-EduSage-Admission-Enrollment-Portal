"""Interchangeable integrations for OCR, Email, SMS, and local file storage."""

from abc import ABC, abstractmethod
from pathlib import Path
import logging
import re
import uuid

from fastapi import UploadFile

from app.core.config import settings
from app.core.exceptions import ValidationAppError

logger = logging.getLogger(__name__)


# ------------------ Persistent Storage Provider ------------------


def sanitize_filename(filename: str) -> str:
    clean = Path(filename).name
    clean = re.sub(r"[^A-Za-z0-9._-]", "_", clean)
    return clean[:180] or "document"


async def save_upload_file(upload_file: UploadFile, subdir: str = "documents") -> tuple[str, int]:
    """Validate and persist an uploaded file to disk. Returns (relative_path, size_bytes)."""
    original = sanitize_filename(upload_file.filename or "upload.bin")
    ext = Path(original).suffix.lower()
    if ext not in settings.allowed_extensions_set:
        raise ValidationAppError(
            f"File type '{ext or 'unknown'}' is not allowed. Allowed: {sorted(settings.allowed_extensions_set)}"
        )

    content = await upload_file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise ValidationAppError(f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB")
    if len(content) == 0:
        raise ValidationAppError("Uploaded file is empty")

    target_dir = settings.upload_path / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}_{original}"
    full_path = target_dir / unique_name
    full_path.write_bytes(content)

    relative_path = f"{subdir}/{unique_name}"
    return relative_path, len(content)


def resolve_storage_path(relative_path: str) -> Path:
    """Resolve a relative storage path safely inside upload_path."""
    base = settings.upload_path.resolve()
    candidate = (base / relative_path).resolve()
    if base not in candidate.parents and candidate != base:
        raise ValidationAppError("Invalid storage path reference")
    return candidate


# ------------------ OCR Provider Abstraction ------------------


class OCRProvider(ABC):
    @abstractmethod
    def extract_text(self, file_path: Path, document_type: str) -> str:
        ...


class MockOCRProvider(OCRProvider):
    """Offline OCR provider returning structured extraction metadata."""

    def extract_text(self, file_path: Path, document_type: str) -> str:
        if file_path.suffix.lower() == ".txt" and file_path.exists():
            try:
                return file_path.read_text(encoding="utf-8", errors="ignore")[:2000]
            except OSError:
                pass
        size_kb = round(file_path.stat().st_size / 1024, 1) if file_path.exists() else 0
        return (
            f"[OCR-Basic Mode] File '{file_path.name}' ({size_kb} KB) registered as {document_type}. "
            "Set OCR_PROVIDER=tesseract with pytesseract installed to enable full optical text extraction."
        )


class TesseractOCRProvider(OCRProvider):
    def extract_text(self, file_path: Path, document_type: str) -> str:
        try:
            import pytesseract  # type: ignore
            from PIL import Image  # type: ignore

            img = Image.open(file_path)
            return pytesseract.image_to_string(img).strip()
        except Exception as exc:
            logger.warning("Tesseract OCR unavailable (%s); falling back to basic OCR.", exc)
            return MockOCRProvider().extract_text(file_path, document_type)


def get_ocr_provider() -> OCRProvider:
    if settings.ocr_provider.lower() == "tesseract":
        return TesseractOCRProvider()
    return MockOCRProvider()


# ------------------ Email & SMS Provider Abstraction ------------------


class NotificationProvider(ABC):
    @abstractmethod
    def send(self, recipient: str, subject: str, body: str) -> dict:
        ...


class ConsoleEmailProvider(NotificationProvider):
    def send(self, recipient: str, subject: str, body: str) -> dict:
        logger.info("[EMAIL:console] To=%s | Subject=%s | Body=%s", recipient, subject, body[:120])
        return {"provider": "console", "status": "SENT"}


class ConsoleSMSProvider(NotificationProvider):
    def send(self, recipient: str, subject: str, body: str) -> dict:
        logger.info("[SMS:console] To=%s | Body=%s", recipient, body[:120])
        return {"provider": "console", "status": "SENT"}


def get_email_provider() -> NotificationProvider:
    # SMTP hook ready for production configuration
    return ConsoleEmailProvider()


def get_sms_provider() -> NotificationProvider:
    return ConsoleSMSProvider()
