"""Authentication, registration, password reset, and user management service."""

from datetime import datetime, timedelta, timezone
from typing import Optional
import secrets

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.exceptions import ConflictError, NotFoundError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_reset_token,
    hash_password,
    verify_password,
)
from app.models.academic import Student
from app.models.auth import PasswordResetToken, Role, User, UserRole
from app.models.base import RoleName
from app.schemas.auth import (
    PasswordResetConfirm,
    RegisterRequest,
    TokenResponse,
    UserCreate,
    UserResponse,
    UserUpdate,
)
from app.services.common import create_notification, record_audit_log


def serialize_user(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        full_name=user.full_name,
        phone=user.phone,
        is_active=user.is_active,
        is_verified=user.is_verified,
        roles=sorted(user.role_names),
        last_login_at=user.last_login_at,
        created_at=user.created_at,
        student_id=user.student_profile.id if user.student_profile else None,
        reviewer_id=user.reviewer_profile.id if user.reviewer_profile else None,
    )


def _get_or_create_role(db: Session, role_name: str) -> Role:
    role = db.query(Role).filter(Role.name == role_name).first()
    if not role:
        role = Role(name=role_name, description=f"{role_name} role", permissions=[])
        db.add(role)
        db.flush()
    return role


def _generate_student_number(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    suffix = secrets.token_hex(3).upper()
    candidate = f"EDU-{year}-{suffix}"
    while db.query(Student).filter(Student.student_number == candidate).first():
        candidate = f"EDU-{year}-{secrets.token_hex(3).upper()}"
    return candidate


def register_student(db: Session, payload: RegisterRequest) -> TokenResponse:
    email_norm = payload.email.lower()
    if db.query(User).filter(User.email == email_norm).first():
        raise ConflictError("An account with this email already exists")

    user = User(
        email=email_norm,
        password_hash=hash_password(payload.password),
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        phone=payload.phone,
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    db.flush()

    student_role = _get_or_create_role(db, RoleName.STUDENT.value)
    db.add(UserRole(user_id=user.id, role_id=student_role.id))

    student = Student(
        user_id=user.id,
        student_number=_generate_student_number(db),
    )
    db.add(student)
    db.flush()

    create_notification(
        db,
        user.id,
        "Welcome to Nexgile-EduSage!",
        "Your student portal account is active. Complete your profile and start your first application.",
        category="ONBOARDING",
        link="/student/profile",
    )
    record_audit_log(db, "USER_REGISTER", "User", user.id, actor_id=user.id, details={"email": email_norm})
    db.commit()

    user = (
        db.query(User)
        .options(
            joinedload(User.user_roles).joinedload(UserRole.role),
            joinedload(User.student_profile),
            joinedload(User.reviewer_profile),
        )
        .filter(User.id == user.id)
        .one()
    )
    return issue_tokens(user)


def create_user_admin(db: Session, payload: UserCreate, actor_id: int) -> User:
    email_norm = payload.email.lower()
    if db.query(User).filter(User.email == email_norm).first():
        raise ConflictError("An account with this email already exists")

    user = User(
        email=email_norm,
        password_hash=hash_password(payload.password),
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        phone=payload.phone,
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    db.flush()

    for role_enum in payload.roles:
        role = _get_or_create_role(db, role_enum.value)
        db.add(UserRole(user_id=user.id, role_id=role.id, assigned_by=actor_id))
        if role_enum == RoleName.STUDENT and not db.query(Student).filter(Student.user_id == user.id).first():
            db.add(Student(user_id=user.id, student_number=_generate_student_number(db)))

    record_audit_log(
        db, "USER_CREATE", "User", user.id, actor_id=actor_id, details={"roles": [r.value for r in payload.roles]}
    )
    db.commit()
    return (
        db.query(User)
        .options(
            joinedload(User.user_roles).joinedload(UserRole.role),
            joinedload(User.student_profile),
            joinedload(User.reviewer_profile),
        )
        .filter(User.id == user.id)
        .one()
    )


def issue_tokens(user: User) -> TokenResponse:
    roles = sorted(user.role_names)
    access_token = create_access_token(subject=str(user.id), roles=roles, extra_claims={"email": user.email})
    refresh_token = create_refresh_token(subject=str(user.id))
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
        user=serialize_user(user),
    )


def authenticate_user(db: Session, email: str, password: str) -> TokenResponse:
    user = (
        db.query(User)
        .options(
            joinedload(User.user_roles).joinedload(UserRole.role),
            joinedload(User.student_profile),
            joinedload(User.reviewer_profile),
        )
        .filter(User.email == email.lower())
        .first()
    )
    if not user or not verify_password(password, user.password_hash):
        raise UnauthorizedError("Invalid email or password")
    if not user.is_active:
        raise UnauthorizedError("This account has been deactivated")

    user.last_login_at = datetime.now(timezone.utc)
    record_audit_log(db, "USER_LOGIN", "User", user.id, actor_id=user.id)
    db.commit()
    return issue_tokens(user)


def refresh_access_token(db: Session, refresh_token: str) -> TokenResponse:
    try:
        payload = decode_token(refresh_token)
    except ValueError as exc:
        raise UnauthorizedError(str(exc)) from exc
    if payload.get("type") != "refresh":
        raise UnauthorizedError("Invalid refresh token")

    user_id = int(payload["sub"])
    user = (
        db.query(User)
        .options(
            joinedload(User.user_roles).joinedload(UserRole.role),
            joinedload(User.student_profile),
            joinedload(User.reviewer_profile),
        )
        .filter(User.id == user_id)
        .first()
    )
    if not user or not user.is_active:
        raise UnauthorizedError("User not found or inactive")
    return issue_tokens(user)


def request_password_reset(db: Session, email: str) -> Optional[str]:
    user = db.query(User).filter(User.email == email.lower()).first()
    if not user:
        return None
    token_str = generate_reset_token()
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.password_reset_expire_minutes)
    db.add(PasswordResetToken(user_id=user.id, token=token_str, expires_at=expires))
    record_audit_log(db, "PASSWORD_RESET_REQUEST", "User", user.id, actor_id=user.id)
    db.commit()
    return token_str


def confirm_password_reset(db: Session, payload: PasswordResetConfirm) -> None:
    record = db.query(PasswordResetToken).filter(PasswordResetToken.token == payload.token).first()
    if not record or record.used_at is not None:
        raise UnauthorizedError("Invalid or already used password reset token")
    exp = record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise UnauthorizedError("Password reset token has expired")

    user = db.query(User).filter(User.id == record.user_id).first()
    if not user:
        raise NotFoundError("User not found")
    user.password_hash = hash_password(payload.new_password)
    record.used_at = datetime.now(timezone.utc)
    record_audit_log(db, "PASSWORD_RESET_CONFIRM", "User", user.id, actor_id=user.id)
    db.commit()


def list_users(
    db: Session,
    search: Optional[str],
    role_filter: Optional[str],
    offset: int,
    limit: int,
) -> tuple[list[User], int]:
    query = db.query(User).options(
        joinedload(User.user_roles).joinedload(UserRole.role),
        joinedload(User.student_profile),
        joinedload(User.reviewer_profile),
    )
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(User.email.ilike(pattern), User.first_name.ilike(pattern), User.last_name.ilike(pattern))
        )
    if role_filter:
        query = query.join(User.user_roles).join(UserRole.role).filter(Role.name == role_filter)

    total = query.distinct().count()
    users = query.distinct().order_by(User.created_at.desc()).offset(offset).limit(limit).all()
    return users, total


def update_user_admin(db: Session, user_id: int, payload: UserUpdate, actor_id: int) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise NotFoundError("User not found")

    if payload.first_name is not None:
        user.first_name = payload.first_name.strip()
    if payload.last_name is not None:
        user.last_name = payload.last_name.strip()
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.roles is not None:
        db.query(UserRole).filter(UserRole.user_id == user.id).delete()
        for role_enum in payload.roles:
            role = _get_or_create_role(db, role_enum.value)
            db.add(UserRole(user_id=user.id, role_id=role.id, assigned_by=actor_id))

    record_audit_log(db, "USER_UPDATE", "User", user.id, actor_id=actor_id)
    db.commit()
    return (
        db.query(User)
        .options(
            joinedload(User.user_roles).joinedload(UserRole.role),
            joinedload(User.student_profile),
            joinedload(User.reviewer_profile),
        )
        .filter(User.id == user.id)
        .one()
    )
