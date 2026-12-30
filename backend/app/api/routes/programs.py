"""Academic Program catalog and dynamic form schema routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import PaginationParams, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.academic import Department, Program
from app.models.application import Application
from app.models.auth import User
from app.models.base import RoleName
from app.schemas.academic import ProgramCreate, ProgramResponse, ProgramUpdate
from app.schemas.common import PaginatedResponse
from app.services.common import build_pagination_meta

router = APIRouter(prefix="/programs", tags=["Programs"])


def _serialize_program(p: Program, app_count: int = 0) -> ProgramResponse:
    return ProgramResponse(
        id=p.id,
        department_id=p.department_id,
        department_name=p.department.name if p.department else None,
        institution_name=p.department.institution.name if (p.department and p.department.institution) else None,
        name=p.name,
        code=p.code,
        degree_level=p.degree_level,
        duration_months=p.duration_months,
        tuition_fee=float(p.tuition_fee),
        application_fee=float(p.application_fee),
        deposit_amount=float(p.deposit_amount),
        capacity=p.capacity,
        min_gpa=p.min_gpa,
        description=p.description,
        required_documents=list(p.required_documents or []),
        dynamic_form_schema=list(p.dynamic_form_schema or []),
        eligibility_criteria=dict(p.eligibility_criteria or {}),
        is_active=p.is_active,
        application_count=app_count,
    )


@router.get("", response_model=PaginatedResponse[ProgramResponse])
def list_programs(
    degree_level: Optional[str] = Query(None),
    department_id: Optional[int] = Query(None),
    active_only: bool = Query(True),
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ProgramResponse]:
    """Browse academic programs with filtering and pagination (public)."""
    query = db.query(Program).options(joinedload(Program.department).joinedload(Department.institution))
    if active_only:
        query = query.filter(Program.is_active.is_(True))
    if degree_level:
        query = query.filter(Program.degree_level.ilike(degree_level))
    if department_id:
        query = query.filter(Program.department_id == department_id)
    if pagination.search:
        pat = f"%{pagination.search}%"
        query = query.filter(or_(Program.name.ilike(pat), Program.code.ilike(pat), Program.description.ilike(pat)))

    total = query.count()
    programs = query.order_by(Program.name.asc()).offset(pagination.offset).limit(pagination.page_size).all()

    counts = dict(
        db.query(Application.program_id, func.count(Application.id))
        .group_by(Application.program_id)
        .all()
    )
    return PaginatedResponse(
        items=[_serialize_program(p, counts.get(p.id, 0)) for p in programs],
        meta=build_pagination_meta(pagination.page, pagination.page_size, total),
    )


@router.get("/{program_id}", response_model=ProgramResponse)
def get_program(program_id: int, db: Session = Depends(get_db)) -> ProgramResponse:
    p = (
        db.query(Program)
        .options(joinedload(Program.department).joinedload(Department.institution))
        .filter(Program.id == program_id)
        .first()
    )
    if not p:
        raise NotFoundError("Program not found")
    count = db.query(func.count(Application.id)).filter(Application.program_id == p.id).scalar() or 0
    return _serialize_program(p, count)


@router.post("", response_model=ProgramResponse, status_code=status.HTTP_201_CREATED)
def create_program(
    payload: ProgramCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
) -> ProgramResponse:
    data = payload.model_dump()
    data["dynamic_form_schema"] = [f.model_dump() for f in payload.dynamic_form_schema]
    program = Program(**data)
    db.add(program)
    db.commit()
    db.refresh(program)
    program = (
        db.query(Program)
        .options(joinedload(Program.department).joinedload(Department.institution))
        .filter(Program.id == program.id)
        .one()
    )
    return _serialize_program(program, 0)


@router.patch("/{program_id}", response_model=ProgramResponse)
def update_program(
    program_id: int,
    payload: ProgramUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
) -> ProgramResponse:
    program = db.query(Program).filter(Program.id == program_id).first()
    if not program:
        raise NotFoundError("Program not found")
    for key, val in payload.model_dump(exclude_unset=True).items():
        if key == "dynamic_form_schema" and val is not None:
            val = [item.model_dump() if hasattr(item, "model_dump") else item for item in val]
        setattr(program, key, val)
    db.commit()
    db.refresh(program)
    program = (
        db.query(Program)
        .options(joinedload(Program.department).joinedload(Department.institution))
        .filter(Program.id == program.id)
        .one()
    )
    count = db.query(func.count(Application.id)).filter(Application.program_id == program.id).scalar() or 0
    return _serialize_program(program, count)
