"""Admission decisions (with mandatory human approval), admission letters, waitlist, offers, and appeals."""

from datetime import datetime, timezone
import secrets

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, has_any_role, require_roles
from app.core.database import get_db
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.models.academic import Student
from app.models.application import Application
from app.models.auth import User
from app.models.base import AppealStatus, ApplicationStatus, DecisionType, DepositStatus, RoleName
from app.models.review import AdmissionDecision, Appeal, EnrollmentRecord
from app.schemas.review import (
    AdmissionDecisionCreate,
    AdmissionDecisionResponse,
    AppealCreate,
    AppealResolveRequest,
    AppealResponse,
    OfferResponseRequest,
)
from app.services.common import create_notification, record_audit_log

router = APIRouter(prefix="/admissions", tags=["Admissions & Decisions"])


def _generate_admission_letter(app: Application, decision: DecisionType, conditions: str | None) -> str:
    student_name = app.student.user.full_name if (app.student and app.student.user) else "Applicant"
    program_name = app.program.name if app.program else "the selected program"
    cycle_name = app.cycle.name if app.cycle else "the upcoming term"
    today_str = datetime.now(timezone.utc).strftime("%B %d, %Y")
    if decision == DecisionType.ACCEPTED:
        cond_text = f"\n\nConditions of Admission:\n{conditions}" if conditions else ""
        return (
            f"Date: {today_str}\n\n"
            f"Dear {student_name},\n\n"
            f"Congratulations! On behalf of the Admissions Committee at Nexgile-EduSage University, "
            f"I am delighted to offer you admission to the {program_name} program for {cycle_name} "
            f"(Application #{app.application_number}).{cond_text}\n\n"
            f"Please confirm your offer acceptance and submit your enrollment deposit through the Student Portal.\n\n"
            f"Warm regards,\nOffice of Admissions\nNexgile-EduSage University"
        )
    if decision == DecisionType.WAITLISTED:
        return (
            f"Date: {today_str}\n\nDear {student_name},\n\n"
            f"Thank you for applying to {program_name} ({cycle_name}). After careful committee review, "
            f"your application #{app.application_number} has been placed on our active waitlist. "
            f"We will notify you promptly as seats become available.\n\nSincerely,\nOffice of Admissions"
        )
    return (
        f"Date: {today_str}\n\nDear {student_name},\n\n"
        f"Thank you for your interest in {program_name} at Nexgile-EduSage University. "
        f"After holistic review of application #{app.application_number}, we regret that we are unable "
        f"to offer you admission for {cycle_name}. If you believe material information was overlooked, "
        f"you may submit an appeal through the Student Portal.\n\nSincerely,\nOffice of Admissions"
    )


def _serialize_decision(d: AdmissionDecision, decider_name: str | None = None) -> AdmissionDecisionResponse:
    app = d.application
    student_user = app.student.user if (app and app.student) else None
    return AdmissionDecisionResponse(
        id=d.id,
        application_id=d.application_id,
        application_number=app.application_number if app else None,
        student_name=student_user.full_name if student_user else None,
        program_name=app.program.name if (app and app.program) else None,
        decision=d.decision,
        decided_by_id=d.decided_by_id,
        decided_by_name=decider_name,
        human_approved=d.human_approved,
        decision_date=d.decision_date,
        rationale=d.rationale,
        conditions=d.conditions,
        admission_letter_content=d.admission_letter_content,
        waitlist_rank=d.waitlist_rank,
        offer_accepted=d.offer_accepted,
        offer_responded_at=d.offer_responded_at,
    )


@router.get("/decisions", response_model=list[AdmissionDecisionResponse])
def list_decisions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AdmissionDecisionResponse]:
    q = db.query(AdmissionDecision).options(
        joinedload(AdmissionDecision.application).joinedload(Application.student).joinedload(Student.user),
        joinedload(AdmissionDecision.application).joinedload(Application.program),
    )
    if not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER, RoleName.REVIEWER, RoleName.COUNSELOR):
        if not current_user.student_profile:
            return []
        q = q.join(AdmissionDecision.application).filter(Application.student_id == current_user.student_profile.id)

    decisions = q.order_by(AdmissionDecision.decision_date.desc()).all()
    decider_ids = list({d.decided_by_id for d in decisions})
    deciders = {u.id: u.full_name for u in db.query(User).filter(User.id.in_(decider_ids)).all()} if decider_ids else {}
    return [_serialize_decision(d, deciders.get(d.decided_by_id)) for d in decisions]


@router.post("/decisions", response_model=AdmissionDecisionResponse, status_code=status.HTTP_201_CREATED)
def record_decision(
    payload: AdmissionDecisionCreate,
    officer: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
    db: Session = Depends(get_db),
) -> AdmissionDecisionResponse:
    """Create or update a human-approved admission decision and generate the decision letter."""
    app = (
        db.query(Application)
        .options(
            joinedload(Application.student).joinedload(Student.user),
            joinedload(Application.program),
            joinedload(Application.cycle),
            joinedload(Application.decision),
        )
        .filter(Application.id == payload.application_id)
        .first()
    )
    if not app:
        raise NotFoundError("Application not found")
    if app.status == ApplicationStatus.DRAFT:
        raise ValidationAppError("Cannot record a decision for a DRAFT application")

    letter = _generate_admission_letter(app, payload.decision, payload.conditions)
    now = datetime.now(timezone.utc)
    if app.decision:
        d = app.decision
        d.decision = payload.decision
        d.decided_by_id = officer.id
        d.human_approved = True
        d.decision_date = now
        d.rationale = payload.rationale
        d.conditions = payload.conditions
        d.admission_letter_content = letter
        d.waitlist_rank = payload.waitlist_rank
    else:
        d = AdmissionDecision(
            application_id=app.id,
            decision=payload.decision,
            decided_by_id=officer.id,
            human_approved=True,
            decision_date=now,
            rationale=payload.rationale,
            conditions=payload.conditions,
            admission_letter_content=letter,
            waitlist_rank=payload.waitlist_rank,
        )
        db.add(d)

    status_map = {
        DecisionType.ACCEPTED: ApplicationStatus.ACCEPTED,
        DecisionType.REJECTED: ApplicationStatus.REJECTED,
        DecisionType.WAITLISTED: ApplicationStatus.WAITLISTED,
    }
    prev_status = app.status.value
    app.status = status_map[payload.decision]
    history = list(app.status_history or [])
    history.append({"from": prev_status, "to": app.status.value, "at": now.isoformat(), "by": officer.id, "reason": payload.rationale or "Admission decision recorded"})
    app.status_history = history

    if app.student and app.student.user_id:
        create_notification(
            db,
            app.student.user_id,
            f"Admission Decision Available ({payload.decision.value})",
            f"A decision has been released for application {app.application_number}.",
            category="DECISION",
            link=f"/student/applications/{app.id}",
        )
    record_audit_log(
        db, "ADMISSION_DECISION", "AdmissionDecision", app.id, actor_id=officer.id, details={"decision": payload.decision.value, "human_approved": True}
    )
    db.commit()
    db.refresh(d)
    return _serialize_decision(d, officer.full_name)


@router.post("/decisions/{decision_id}/respond", response_model=AdmissionDecisionResponse)
def respond_to_offer(
    decision_id: int,
    payload: OfferResponseRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AdmissionDecisionResponse:
    """Allow an accepted student to accept or decline their admission offer."""
    d = (
        db.query(AdmissionDecision)
        .options(joinedload(AdmissionDecision.application).joinedload(Application.student).joinedload(Student.user), joinedload(AdmissionDecision.application).joinedload(Application.program))
        .filter(AdmissionDecision.id == decision_id)
        .first()
    )
    if not d:
        raise NotFoundError("Decision not found")
    if d.application.student.user_id != current_user.id and not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER):
        raise ForbiddenError("Not authorized to respond to this offer")
    if d.decision != DecisionType.ACCEPTED:
        raise ValidationAppError("Only ACCEPTED offers can be accepted or declined")

    d.offer_accepted = payload.accept
    d.offer_responded_at = datetime.now(timezone.utc)
    if payload.accept:
        existing_enr = db.query(EnrollmentRecord).filter(EnrollmentRecord.application_id == d.application_id).first()
        if not existing_enr:
            tuition = float(d.application.program.tuition_fee) if d.application.program else 0.0
            deposit = float(d.application.program.deposit_amount) if d.application.program else 500.0
            db.add(
                EnrollmentRecord(
                    application_id=d.application_id,
                    enrollment_number=f"ENR-{datetime.now(timezone.utc).year}-{secrets.token_hex(3).upper()}",
                    deposit_amount=deposit,
                    deposit_status=DepositStatus.PENDING,
                    tuition_total=tuition,
                    scholarship_offset=0.0,
                    net_tuition_due=tuition,
                    registration_status="OFFER_ACCEPTED",
                )
            )
    else:
        d.application.status = ApplicationStatus.WITHDRAWN

    db.commit()
    db.refresh(d)
    return _serialize_decision(d)


@router.get("/appeals", response_model=list[AppealResponse])
def list_appeals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AppealResponse]:
    q = db.query(Appeal).options(joinedload(Appeal.application))
    if not has_any_role(current_user, RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER):
        q = q.filter(Appeal.submitted_by_id == current_user.id)
    rows = q.order_by(Appeal.created_at.desc()).all()
    return [
        AppealResponse(
            id=a.id,
            application_id=a.application_id,
            application_number=a.application.application_number if a.application else None,
            submitted_by_id=a.submitted_by_id,
            reason=a.reason,
            supporting_details=a.supporting_details,
            status=a.status,
            reviewed_by_id=a.reviewed_by_id,
            resolution_notes=a.resolution_notes,
            resolved_at=a.resolved_at,
            created_at=a.created_at,
        )
        for a in rows
    ]


@router.post("/appeals", response_model=AppealResponse, status_code=status.HTTP_201_CREATED)
def submit_appeal(
    payload: AppealCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AppealResponse:
    app = db.query(Application).options(joinedload(Application.student)).filter(Application.id == payload.application_id).first()
    if not app:
        raise NotFoundError("Application not found")
    if app.student.user_id != current_user.id:
        raise ForbiddenError("You can only appeal your own application")
    if app.status not in {ApplicationStatus.REJECTED, ApplicationStatus.WAITLISTED}:
        raise ValidationAppError("Appeals may only be filed for REJECTED or WAITLISTED applications")
    if db.query(Appeal).filter(Appeal.application_id == app.id, Appeal.status.in_([AppealStatus.SUBMITTED, AppealStatus.UNDER_REVIEW])).first():
        raise ConflictError("An active appeal already exists for this application")

    appeal = Appeal(
        application_id=app.id,
        submitted_by_id=current_user.id,
        reason=payload.reason,
        supporting_details=payload.supporting_details,
    )
    db.add(appeal)
    db.commit()
    db.refresh(appeal)
    return AppealResponse(
        id=appeal.id,
        application_id=appeal.application_id,
        application_number=app.application_number,
        submitted_by_id=appeal.submitted_by_id,
        reason=appeal.reason,
        supporting_details=appeal.supporting_details,
        status=appeal.status,
        created_at=appeal.created_at,
    )


@router.post("/appeals/{appeal_id}/resolve", response_model=AppealResponse)
def resolve_appeal(
    appeal_id: int,
    payload: AppealResolveRequest,
    officer: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
    db: Session = Depends(get_db),
) -> AppealResponse:
    appeal = db.query(Appeal).options(joinedload(Appeal.application)).filter(Appeal.id == appeal_id).first()
    if not appeal:
        raise NotFoundError("Appeal not found")
    appeal.status = payload.status
    appeal.resolution_notes = payload.resolution_notes
    appeal.reviewed_by_id = officer.id
    appeal.resolved_at = datetime.now(timezone.utc)
    if payload.status == AppealStatus.APPROVED and appeal.application.status == ApplicationStatus.REJECTED:
        appeal.application.status = ApplicationStatus.DECISION_PENDING
    create_notification(
        db,
        appeal.submitted_by_id,
        f"Appeal {payload.status.value}",
        payload.resolution_notes,
        category="APPEAL",
        link=f"/student/applications/{appeal.application_id}",
    )
    db.commit()
    db.refresh(appeal)
    return AppealResponse(
        id=appeal.id,
        application_id=appeal.application_id,
        application_number=appeal.application.application_number if appeal.application else None,
        submitted_by_id=appeal.submitted_by_id,
        reason=appeal.reason,
        supporting_details=appeal.supporting_details,
        status=appeal.status,
        reviewed_by_id=appeal.reviewed_by_id,
        resolution_notes=appeal.resolution_notes,
        resolved_at=appeal.resolved_at,
        created_at=appeal.created_at,
    )
