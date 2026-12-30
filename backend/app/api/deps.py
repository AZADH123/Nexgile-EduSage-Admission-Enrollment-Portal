"""Reusable FastAPI authentication, RBAC, and pagination dependencies."""

from collections.abc import Callable
from typing import Optional

from fastapi import Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.models.auth import User, UserRole
from app.models.base import RoleName

bearer_scheme = HTTPBearer(auto_error=False)


def _load_user(db: Session, user_id: int) -> Optional[User]:
    return (
        db.query(User)
        .options(
            joinedload(User.user_roles).joinedload(UserRole.role),
            joinedload(User.student_profile),
            joinedload(User.reviewer_profile),
        )
        .filter(User.id == user_id)
        .first()
    )


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate Bearer JWT access token and return the active User."""
    if not credentials or not credentials.credentials:
        raise UnauthorizedError("Missing authentication bearer token")
    try:
        payload = decode_token(credentials.credentials)
    except ValueError as exc:
        raise UnauthorizedError(str(exc)) from exc

    if payload.get("type") != "access":
        raise UnauthorizedError("Invalid token type")

    sub = payload.get("sub")
    if not sub or not str(sub).isdigit():
        raise UnauthorizedError("Invalid token subject")

    user = _load_user(db, int(sub))
    if not user or not user.is_active:
        raise UnauthorizedError("User account not found or deactivated")
    return user


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Return authenticated user if valid token provided, else None (for public endpoints)."""
    if not credentials or not credentials.credentials:
        return None
    try:
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            return None
        sub = payload.get("sub")
        if not sub or not str(sub).isdigit():
            return None
        user = _load_user(db, int(sub))
        return user if (user and user.is_active) else None
    except ValueError:
        return None


def require_roles(*allowed_roles: RoleName | str) -> Callable[[User], User]:
    """Dependency factory enforcing RBAC role membership."""
    allowed = {r.value if isinstance(r, RoleName) else r for r in allowed_roles}

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        user_roles = set(current_user.role_names)
        if RoleName.SUPER_ADMIN.value in user_roles:
            return current_user
        if not (user_roles & allowed):
            raise ForbiddenError(
                f"Access denied. Requires one of roles: {', '.join(sorted(allowed))}"
            )
        return current_user

    return _checker


def has_any_role(user: User, *roles: RoleName | str) -> bool:
    """Helper to check whether a user possesses any specified role (SUPER_ADMIN always passes)."""
    user_roles = set(user.role_names)
    if RoleName.SUPER_ADMIN.value in user_roles:
        return True
    allowed = {r.value if isinstance(r, RoleName) else r for r in roles}
    return bool(user_roles & allowed)


class PaginationParams:
    def __init__(
        self,
        page: int = Query(1, ge=1, description="Page number"),
        page_size: int = Query(20, ge=1, le=200, description="Items per page"),
        search: Optional[str] = Query(None, description="Search term"),
        sort_by: Optional[str] = Query(None, description="Field to sort by"),
        sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    ) -> None:
        self.page = page
        self.page_size = page_size
        self.search = search.strip() if search else None
        self.sort_by = sort_by
        self.sort_order = sort_order

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size
