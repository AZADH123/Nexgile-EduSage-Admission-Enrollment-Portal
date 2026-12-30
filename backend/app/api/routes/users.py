"""User and Role management routes (admin-only)."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.auth import Role, User
from app.models.base import RoleName
from app.schemas.auth import RoleResponse, UserCreate, UserResponse, UserUpdate
from app.schemas.common import PaginatedResponse
from app.services import auth_service
from app.services.common import build_pagination_meta

router = APIRouter(prefix="/users", tags=["Users & Roles"])


@router.get("/roles", response_model=list[RoleResponse])
def list_roles(
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
) -> list[RoleResponse]:
    """List all defined system roles."""
    roles = db.query(Role).order_by(Role.name.asc()).all()
    return [RoleResponse.model_validate(r) for r in roles]


@router.get("", response_model=PaginatedResponse[UserResponse])
def list_users(
    role: Optional[str] = Query(None),
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
    _admin: User = Depends(
        require_roles(
            RoleName.INSTITUTION_ADMIN,
            RoleName.ADMISSION_OFFICER,
            RoleName.COUNSELOR,
            RoleName.RECRUITMENT_MANAGER,
        )
    ),
) -> PaginatedResponse[UserResponse]:
    """List users with optional search and role filtering."""
    users, total = auth_service.list_users(db, pagination.search, role, pagination.offset, pagination.page_size)
    return PaginatedResponse(
        items=[auth_service.serialize_user(u) for u in users],
        meta=build_pagination_meta(pagination.page, pagination.page_size, total),
    )


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN)),
) -> UserResponse:
    """Create a user with specified roles (admin only)."""
    user = auth_service.create_user_admin(db, payload, actor_id=admin.id)
    return auth_service.serialize_user(user)


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
) -> UserResponse:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise NotFoundError("User not found")
    return auth_service.serialize_user(user)


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN)),
) -> UserResponse:
    """Update user details, active status, or assigned roles."""
    user = auth_service.update_user_admin(db, user_id, payload, actor_id=admin.id)
    return auth_service.serialize_user(user)
