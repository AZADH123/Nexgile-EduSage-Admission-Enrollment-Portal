"""Application lifecycle, state-machine validation, missing-document checks, and serialization."""

from datetime import datetime, timezone
import secrets

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ValidationAppError
from app.models.academic import AdmissionCycle, Program, Student
from app.models.application import Application, ApplicationAnswer
from app.models.base import ALLOWED_APPLICATION_TRANSITIONS, ApplicationStatus, FeeStatus
from app.schemas.application import ApplicationAnswerResponse, ApplicationCreate, ApplicationResponse, ApplicationUpdate
from app.services.common import create_notification, record_audit_log


def generate_application_number(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    candidate = f"APP-{year}-{secrets.token_hex(3).upper()}"
    while db.query(Application).filter(Application.application_number == candidate).first():
        candidate = f"APP-{year}-{secrets.token_hex(3).upper()}"
    return candidate


def compute_missing_documents(app: Application) -> list[str]:
    required = list(app.program.required_documents or []) if app.program else []
    uploaded_types = {doc.document_type.value for doc in (app.documents or [])}
    return [req for req in required if req not in uploaded_types]


def serialize_application(app: Application) -> ApplicationResponse:
    student_user = app.student.user if (app.student and app.student.user) else None
    return ApplicationResponse(
        id=app.id,
        application_number=app.application_number,
        student_id=app.student_id,
        student_name=student_user.full_name if student_user else None,
        student_email=student_user.email if student_user else None,
        program_id=app.program_id,
        program_name=app.program.name if app.program else None,
        program_code=app.program.code if app.program else None,
        cycle_id=app.cycle_id,
        cycle_name=app.cycle.name if app.cycle else None,
        status=app.status,
        personal_statement=app.personal_statement,
        gpa_snapshot=app.gpa_snapshot,
        fee_status=app.fee_status,
        fee_paid_at=app.fee_paid_at,
        submitted_at=app.submitted_at,
        source_channel=app.source_channel,
        status_history=list(app.status_history or []),
        missing_documents=compute_missing_documents(app),
        answers=[ApplicationAnswerResponse.model_validate(a) for a in (app.answers or [])],
        document_count=len(app.documents or []),
        created_at=app.created_at,
        updated_at=app.updated_at,
    )


def create_application(db: Session, student: Student, payload: ApplicationCreate, actor_id: int) -> Application:
    program = db.query(Program).filter(Program.id == payload.program_id, Program.is_active.is_(True)).first()
    if not program:
        raise ValidationAppError("Selected program does not exist or is inactive")
    cycle = db.query(AdmissionCycle).filter(AdmissionCycle.id == payload.cycle_id).first()
    if not cycle:
        raise ValidationAppError("Selected admission cycle does not exist")

    existing = (
        db.query(Application)
        .filter(
            Application.student_id == student.id,
            Application.program_id == payload.program_id,
            Application.cycle_id == payload.cycle_id,
        )
        .first()
    )
    if existing:
        raise ConflictError("You already have an application for this program and admission cycle")

    now_iso = datetime.now(timezone.utc).isoformat()
    app = Application(
        application_number=generate_application_number(db),
        student_id=student.id,
        program_id=program.id,
        cycle_id=cycle.id,
        status=ApplicationStatus.DRAFT,
        personal_statement=payload.personal_statement,
        gpa_snapshot=payload.gpa_snapshot if payload.gpa_snapshot is not None else student.calculated_gpa,
        fee_status=FeeStatus.UNPAID,
        source_channel=payload.source_channel or "Direct Portal",
        status_history=[{"from": None, "to": ApplicationStatus.DRAFT.value, "at": now_iso, "by": actor_id, "reason": "Created draft"}],
    )
    db.add(app)
    db.flush()

    for ans in payload.answers:
        db.add(
            ApplicationAnswer(
                application_id=app.id,
                field_key=ans.field_key,
                field_label=ans.field_label,
                answer_value=ans.answer_value,
            )
        )

    record_audit_log(db, "APPLICATION_CREATE", "Application", app.id, actor_id=actor_id)
    db.commit()
    db.refresh(app)
    return app


def update_application_draft(db: Session, app: Application, payload: ApplicationUpdate, actor_id: int) -> Application:
    if payload.personal_statement is not None:
        app.personal_statement = payload.personal_statement
    if payload.source_channel is not None:
        app.source_channel = payload.source_channel
    if payload.gpa_snapshot is not None:
        app.gpa_snapshot = payload.gpa_snapshot
    if payload.answers is not None:
        existing_by_key = {a.field_key: a for a in app.answers}
        for ans in payload.answers:
            if ans.field_key in existing_by_key:
                existing_by_key[ans.field_key].answer_value = ans.answer_value
                existing_by_key[ans.field_key].field_label = ans.field_label
            else:
                db.add(
                    ApplicationAnswer(
                        application_id=app.id,
                        field_key=ans.field_key,
                        field_label=ans.field_label,
                        answer_value=ans.answer_value,
                    )
                )
    record_audit_log(db, "APPLICATION_UPDATE", "Application", app.id, actor_id=actor_id)
    db.commit()
    db.refresh(app)
    return app


def transition_application_status(
    db: Session,
    app: Application,
    target_status: ApplicationStatus,
    actor_id: int,
    reason: str | None = None,
    notify_student: bool = True,
) -> Application:
    """Enforce valid application lifecycle state transitions and append immutable history."""
    current = app.status
    if target_status == current:
        return app
    allowed = ALLOWED_APPLICATION_TRANSITIONS.get(current, set())
    if target_status not in allowed:
        raise ValidationAppError(
            f"Invalid application transition from {current.value} to {target_status.value}. "
            f"Allowed: {sorted(s.value for s in allowed)}"
        )

    app.status = target_status
    if target_status == ApplicationStatus.SUBMITTED and not app.submitted_at:
        app.submitted_at = datetime.now(timezone.utc)

    history = list(app.status_history or [])
    history.append(
        {
            "from": current.value,
            "to": target_status.value,
            "at": datetime.now(timezone.utc).isoformat(),
            "by": actor_id,
            "reason": reason or f"Transitioned to {target_status.value}",
        }
    )
    app.status_history = history

    if notify_student and app.student and app.student.user_id:
        create_notification(
            db,
            app.student.user_id,
            f"Application {app.application_number} Updated",
            f"Your application status changed from {current.value} to {target_status.value}.",
            category="APPLICATION",
            link=f"/student/applications/{app.id}",
        )

    record_audit_log(
        db,
        "APPLICATION_STATUS_TRANSITION",
        "Application",
        app.id,
        actor_id=actor_id,
        details={"from": current.value, "to": target_status.value, "reason": reason},
    )
    db.commit()
    db.refresh(app)
    return app
