"""Shared Pydantic v2 response wrappers, pagination, and validators."""

from typing import Generic, Optional, TypeVar
import re

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")

PHONE_REGEX = re.compile(r"^\+?[0-9\s\-().]{7,25}$")
PASSWORD_UPPER = re.compile(r"[A-Z]")
PASSWORD_LOWER = re.compile(r"[a-z]")
PASSWORD_DIGIT = re.compile(r"[0-9]")


def validate_phone(value: Optional[str]) -> Optional[str]:
    if value is None or value == "":
        return None
    if not PHONE_REGEX.match(value.strip()):
        raise ValueError("Invalid phone number format")
    return value.strip()


def validate_password_strength(value: str) -> str:
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters long")
    if not PASSWORD_UPPER.search(value):
        raise ValueError("Password must contain at least one uppercase letter")
    if not PASSWORD_LOWER.search(value):
        raise ValueError("Password must contain at least one lowercase letter")
    if not PASSWORD_DIGIT.search(value):
        raise ValueError("Password must contain at least one digit")
    return value


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class MessageResponse(BaseModel):
    message: str
    success: bool = True


class PaginationMeta(BaseModel):
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1, le=200)
    total: int = Field(..., ge=0)
    total_pages: int = Field(..., ge=0)


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    meta: PaginationMeta
