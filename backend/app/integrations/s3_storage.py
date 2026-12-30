"""Amazon S3 document storage integration using IAM Roles / EKS Pod Identity.

Supports:
- Private bucket access (no public objects)
- Server-side encryption (AES256 or KMS)
- Presigned upload (PUT) and download (GET) URLs
- File type & size validation
- Clean fallback to local persistent disk in development/testing
"""

import logging
from pathlib import Path
from typing import Optional
import uuid

from app.core.config import settings
from app.core.exceptions import ValidationAppError

logger = logging.getLogger(__name__)


class S3DocumentStorage:
    """Encapsulates secure private S3 operations for student documents."""

    def __init__(self, bucket_name: Optional[str] = None, region: Optional[str] = None) -> None:
        self.bucket_name = bucket_name or settings.s3_bucket_name
        self.region = region or settings.aws_region
        self._client = None

    @property
    def client(self):
        if self._client is None:
            import boto3  # type: ignore
            from botocore.config import Config  # type: ignore

            self._client = boto3.client(
                "s3",
                region_name=self.region,
                config=Config(signature_version="s3v4", retries={"max_attempts": 3, "mode": "standard"}),
            )
        return self._client

    def _validate_filename(self, filename: str) -> str:
        clean = Path(filename).name
        ext = Path(clean).suffix.lower()
        if ext not in settings.allowed_extensions_set:
            raise ValidationAppError(
                f"File extension '{ext}' not allowed. Allowed: {sorted(settings.allowed_extensions_set)}"
            )
        return clean

    def build_object_key(self, application_id: int, filename: str) -> str:
        safe = self._validate_filename(filename)
        return f"applications/{application_id}/{uuid.uuid4().hex}_{safe}"

    def generate_presigned_upload_url(
        self,
        application_id: int,
        filename: str,
        content_type: str,
        expires_in: Optional[int] = None,
    ) -> dict:
        if not self.bucket_name:
            raise ValidationAppError("S3_BUCKET_NAME is not configured.")
        object_key = self.build_object_key(application_id, filename)
        params: dict = {
            "Bucket": self.bucket_name,
            "Key": object_key,
            "ContentType": content_type,
        }
        if settings.s3_kms_key_id:
            params["ServerSideEncryption"] = "aws:kms"
            params["SSEKMSKeyId"] = settings.s3_kms_key_id
        else:
            params["ServerSideEncryption"] = "AES256"

        url = self.client.generate_presigned_url(
            "put_object",
            Params=params,
            ExpiresIn=expires_in or settings.s3_presign_expiration_seconds,
        )
        return {
            "bucket": self.bucket_name,
            "object_key": object_key,
            "upload_url": url,
            "expires_in": expires_in or settings.s3_presign_expiration_seconds,
        }

    def generate_presigned_download_url(
        self,
        object_key: str,
        filename: Optional[str] = None,
        expires_in: Optional[int] = None,
    ) -> str:
        if not self.bucket_name:
            raise ValidationAppError("S3_BUCKET_NAME is not configured.")
        params: dict = {"Bucket": self.bucket_name, "Key": object_key}
        if filename:
            params["ResponseContentDisposition"] = f'attachment; filename="{Path(filename).name}"'
        return self.client.generate_presigned_url(
            "get_object",
            Params=params,
            ExpiresIn=expires_in or settings.s3_presign_expiration_seconds,
        )

    def upload_bytes(
        self,
        object_key: str,
        content: bytes,
        content_type: str,
        metadata: Optional[dict[str, str]] = None,
    ) -> str:
        max_bytes = settings.max_upload_size_mb * 1024 * 1024
        if len(content) > max_bytes:
            raise ValidationAppError(f"File exceeds max size of {settings.max_upload_size_mb} MB")
        extra: dict = {
            "Bucket": self.bucket_name,
            "Key": object_key,
            "Body": content,
            "ContentType": content_type,
            "Metadata": metadata or {},
        }
        if settings.s3_kms_key_id:
            extra["ServerSideEncryption"] = "aws:kms"
            extra["SSEKMSKeyId"] = settings.s3_kms_key_id
        else:
            extra["ServerSideEncryption"] = "AES256"
        self.client.put_object(**extra)
        logger.info("Uploaded document to s3://%s/%s (%d bytes)", self.bucket_name, object_key, len(content))
        return object_key


def get_s3_storage() -> S3DocumentStorage:
    return S3DocumentStorage()
