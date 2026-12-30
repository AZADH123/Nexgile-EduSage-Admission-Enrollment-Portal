"""Institution, Department, and AdmissionCycle routes."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.core.exceptions import ConflictError
from app.models.academic import AdmissionCycle, Department, Institution
from app.models.auth import User
from app.models.base import RoleName
from app.schemas.academic import (
    AdmissionCycleCreate,
    AdmissionCycleResponse,
    DepartmentCreate,
    DepartmentResponse,
    InstitutionCreate,
    InstitutionResponse,
)

router = APIRouter(prefix="/institutions", tags=["Institutions & Cycles"])


@router.get("", response_model=list[InstitutionResponse])
def list_institutions(db: Session = Depends(get_db)) -> list[InstitutionResponse]:
    rows = db.query(Institution).order_by(Institution.name.asc()).all()
    return [InstitutionResponse.model_validate(r) for r in rows]


@router.post("", response_model=InstitutionResponse, status_code=status.HTTP_201_CREATED)
def create_institution(
    payload: InstitutionCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN)),
) -> InstitutionResponse:
    if db.query(Institution).filter(Institution.code == payload.code).first():
        raise ConflictError("Institution code already exists")
    inst = Institution(**payload.model_dump())
    db.add(inst)
    db.commit()
    db.refresh(inst)
    return InstitutionResponse.model_validate(inst)


@router.get("/departments", response_model=list[DepartmentResponse])
def list_departments(db: Session = Depends(get_db)) -> list[DepartmentResponse]:
    rows = db.query(Department).order_by(Department.name.asc()).all()
    return [DepartmentResponse.model_validate(r) for r in rows]


@router.post("/departments", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
) -> DepartmentResponse:
    dept = Department(**payload.model_dump())
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return DepartmentResponse.model_validate(dept)


@router.get("/cycles", response_model=list[AdmissionCycleResponse])
def list_cycles(db: Session = Depends(get_db)) -> list[AdmissionCycleResponse]:
    rows = db.query(AdmissionCycle).order_by(AdmissionCycle.application_deadline.asc()).all()
    return [AdmissionCycleResponse.model_validate(r) for r in rows]


@router.post("/cycles", response_model=AdmissionCycleResponse, status_code=status.HTTP_201_CREATED)
def create_cycle(
    payload: AdmissionCycleCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
) -> AdmissionCycleResponse:
    cycle = AdmissionCycle(**payload.model_dump())
    db.add(cycle)
    db.commit()
    db.refresh(cycle)
    return AdmissionCycleResponse.model_validate(cycle)
