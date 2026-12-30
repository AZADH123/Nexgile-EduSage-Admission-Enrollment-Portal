"""Authentication routes: register, login, logout, refresh, me, password reset."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.auth import User
from app.schemas.auth import (
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UserLogin,
    UserResponse,
)
from app.schemas.common import MessageResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Register a new student account and issue JWT tokens."""
    return auth_service.register_student(db, payload)


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate a user with email and password."""
    return auth_service.authenticate_user(db, payload.email, payload.password)


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshTokenRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Issue a fresh access token using a valid refresh token."""
    return auth_service.refresh_access_token(db, payload.refresh_token)


@router.post("/logout", response_model=MessageResponse)
def logout(_current_user: User = Depends(get_current_user)) -> MessageResponse:
    """Logout current session (stateless JWT client token discard)."""
    return MessageResponse(message="Logged out successfully")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return the authenticated user's profile and roles."""
    return auth_service.serialize_user(current_user)


@router.post("/password-reset/request")
def password_reset_request(payload: PasswordResetRequest, db: Session = Depends(get_db)) -> dict:
    """Initiate a password reset workflow. In development mode returns the reset token."""
    token = auth_service.request_password_reset(db, payload.email)
    resp: dict = {
        "success": True,
        "message": "If an account with that email exists, a password reset link has been sent.",
    }
    if settings.debug and token:
        resp["reset_token_dev"] = token
    return resp


@router.post("/password-reset/confirm", response_model=MessageResponse)
def password_reset_confirm(payload: PasswordResetConfirm, db: Session = Depends(get_db)) -> MessageResponse:
    """Confirm password reset using a valid reset token."""
    auth_service.confirm_password_reset(db, payload)
    return MessageResponse(message="Password has been reset successfully")
