"""Analytics dashboard metrics, Stage A reporting, cohorts, forecasting, exports & ML endpoints."""

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.academic import Program, Student
from app.models.analytics import EnrollmentForecast, ReportSchedule, SavedReport
from app.models.application import Application
from app.models.auth import User
from app.models.base import ApplicationStatus, RoleName
from app.models.crm import Campaign, Event, EventRegistration, Lead
from app.models.financial import FinancialAidAward, Scholarship
from app.models.review import ReviewAssignment
from app.schemas.analytics import (
    CohortCreate,
    CohortResponse,
    ForecastCreate,
    ForecastResponse,
    ReportScheduleCreate,
    ReportScheduleResponse,
    SavedReportCreate,
    SavedReportResponse,
    ScenarioRequest,
)
from app.schemas.common import MessageResponse
from app.services import ml_service, reporting_service
from app.services.common import record_audit_log

router = APIRouter(prefix="/analytics", tags=["Analytics & Reporting"])

STAFF_ANALYTICS_ROLES = (
    RoleName.INSTITUTION_ADMIN,
    RoleName.ADMISSION_OFFICER,
    RoleName.RECRUITMENT_MANAGER,
    RoleName.COUNSELOR,
    RoleName.FINANCIAL_AID_OFFICER,
)


@router.get("/overview")
def get_analytics_overview(
    _staff: User = Depends(require_roles(*STAFF_ANALYTICS_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    """Executive KPIs, real date-grouped trends, conversion rates, program & channel breakdown."""
    total_apps = db.query(func.count(Application.id)).scalar() or 0
    by_status = {st.value: 0 for st in ApplicationStatus}
    for st, cnt in db.query(Application.status, func.count(Application.id)).group_by(Application.status).all():
        by_status[st.value] = cnt

    accepted = by_status["ACCEPTED"] + by_status["ENROLLED"]
    enrolled = by_status["ENROLLED"]
    submitted_or_beyond = total_apps - by_status["DRAFT"]
    decided = accepted + by_status["REJECTED"]

    acceptance_rate = round((accepted / decided) * 100, 1) if decided > 0 else 0.0
    yield_rate = round((enrolled / accepted) * 100, 1) if accepted > 0 else 0.0
    completion_rate = round((submitted_or_beyond / total_apps) * 100, 1) if total_apps > 0 else 0.0

    program_stats = []
    for prog in db.query(Program).all():
        p_total = db.query(func.count(Application.id)).filter(Application.program_id == prog.id).scalar() or 0
        p_acc = (
            db.query(func.count(Application.id))
            .filter(
                Application.program_id == prog.id,
                Application.status.in_([ApplicationStatus.ACCEPTED, ApplicationStatus.ENROLLED]),
            )
            .scalar()
            or 0
        )
        p_enr = (
            db.query(func.count(Application.id))
            .filter(Application.program_id == prog.id, Application.status == ApplicationStatus.ENROLLED)
            .scalar()
            or 0
        )
        program_stats.append(
            {
                "program_id": prog.id,
                "program": prog.name,
                "code": prog.code,
                "degree_level": prog.degree_level,
                "capacity": prog.capacity,
                "applications": p_total,
                "accepted": p_acc,
                "enrolled": p_enr,
            }
        )

    channel_stats = [
        {"channel": ch or "Direct", "count": cnt}
        for ch, cnt in db.query(Application.source_channel, func.count(Application.id))
        .group_by(Application.source_channel)
        .all()
    ]
    demographics = [
        {"country": nat or "Unspecified", "students": cnt}
        for nat, cnt in db.query(Student.nationality, func.count(Student.id)).group_by(Student.nationality).all()
    ]

    # Real database date-grouped monthly trends (replaces legacy proportional estimate)
    trends = reporting_service.get_monthly_trends(db)

    total_aid_awarded = float(db.query(func.coalesce(func.sum(FinancialAidAward.awarded_amount), 0)).scalar() or 0)
    total_leads = db.query(func.count(Lead.id)).scalar() or 0
    pending_reviews = (
        db.query(func.count(ReviewAssignment.id))
        .filter(ReviewAssignment.completed_at.is_(None))
        .scalar()
        or 0
    )

    return {
        "kpis": {
            "total_applications": total_apps,
            "submitted_applications": submitted_or_beyond,
            "pending_reviews": pending_reviews,
            "accepted": by_status["ACCEPTED"],
            "rejected": by_status["REJECTED"],
            "waitlisted": by_status["WAITLISTED"],
            "enrolled": enrolled,
            "total_leads": total_leads,
            "total_aid_awarded": total_aid_awarded,
            "acceptance_rate_pct": acceptance_rate,
            "enrollment_yield_pct": yield_rate,
            "completion_rate_pct": completion_rate,
            "total_events": db.query(func.count(Event.id)).scalar() or 0,
            "event_registrations": db.query(func.count(EventRegistration.id)).scalar() or 0,
            "active_campaigns": db.query(func.count(Campaign.id)).filter(Campaign.is_active.is_(True)).scalar() or 0,
            "active_scholarships": db.query(func.count(Scholarship.id)).filter(Scholarship.is_active.is_(True)).scalar() or 0,
        },
        "status_breakdown": [{"status": k, "count": v} for k, v in by_status.items()],
        "program_performance": program_stats,
        "channel_performance": channel_stats,
        "demographics": demographics,
        "trends": trends,
    }


@router.get("/operational")
def get_operational_dashboard(
    _staff: User = Depends(require_roles(*STAFF_ANALYTICS_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    """Operational SLA, document verification, review backlog, fees, and deposits metrics."""
    return reporting_service.get_operational_metrics(db)


@router.get("/funnel")
def get_enrollment_funnel(
    _staff: User = Depends(require_roles(*STAFF_ANALYTICS_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    """Full recruitment-to-enrollment funnel computed from live database records."""
    return reporting_service.get_enrollment_funnel(db)


@router.get("/cohorts", response_model=list[CohortResponse])
def list_cohorts(
    _staff: User = Depends(require_roles(*STAFF_ANALYTICS_ROLES)),
    db: Session = Depends(get_db),
) -> list[CohortResponse]:
    return reporting_service.list_cohorts(db)


@router.post("/cohorts", response_model=CohortResponse, status_code=status.HTTP_201_CREATED)
def create_cohort(
    payload: CohortCreate,
    staff: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
    db: Session = Depends(get_db),
) -> CohortResponse:
    return reporting_service.create_cohort(db, payload, actor_id=staff.id)


@router.get("/forecasts", response_model=list[ForecastResponse])
def list_forecasts(
    _staff: User = Depends(require_roles(*STAFF_ANALYTICS_ROLES)),
    db: Session = Depends(get_db),
) -> list[ForecastResponse]:
    rows = db.query(EnrollmentForecast).order_by(EnrollmentForecast.created_at.desc()).limit(50).all()
    return [
        ForecastResponse(
            id=f.id,
            program_id=f.program_id,
            cycle_id=f.cycle_id,
            name=f.name,
            model_name=f.model_name,
            projected_applications=f.projected_applications,
            projected_accepted=f.projected_accepted,
            projected_enrolled=f.projected_enrolled,
            projected_yield_pct=f.projected_yield_pct,
            projected_gross_tuition=float(f.projected_gross_tuition),
            projected_aid_cost=float(f.projected_aid_cost),
            projected_net_tuition=float(f.projected_net_tuition),
            assumptions=dict(f.assumptions or {}),
            human_review_required=True,
            created_at=f.created_at,
        )
        for f in rows
    ]


@router.post("/forecasts", response_model=ForecastResponse, status_code=status.HTTP_201_CREATED)
def create_forecast(
    payload: ForecastCreate,
    staff: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER, RoleName.FINANCIAL_AID_OFFICER)),
    db: Session = Depends(get_db),
) -> ForecastResponse:
    f = reporting_service.create_forecast(db, payload, actor_id=staff.id)
    return ForecastResponse(
        id=f.id,
        program_id=f.program_id,
        cycle_id=f.cycle_id,
        name=f.name,
        model_name=f.model_name,
        projected_applications=f.projected_applications,
        projected_accepted=f.projected_accepted,
        projected_enrolled=f.projected_enrolled,
        projected_yield_pct=f.projected_yield_pct,
        projected_gross_tuition=float(f.projected_gross_tuition),
        projected_aid_cost=float(f.projected_aid_cost),
        projected_net_tuition=float(f.projected_net_tuition),
        assumptions=dict(f.assumptions or {}),
        human_review_required=True,
        created_at=f.created_at,
    )


@router.post("/scenarios")
def run_scenario_simulation(
    payload: ScenarioRequest,
    _staff: User = Depends(require_roles(*STAFF_ANALYTICS_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    """Run capacity, tuition, yield, and aid-budget what-if scenario simulation."""
    return reporting_service.simulate_capacity_budget_scenarios(
        db,
        tuition_change_pct=payload.tuition_change_pct,
        aid_budget_change_pct=payload.aid_budget_change_pct,
        yield_delta_pct=payload.yield_delta_pct,
        capacity_change_pct=payload.capacity_change_pct,
    )


@router.get("/reports", response_model=list[SavedReportResponse])
def list_saved_reports(
    current_user: User = Depends(require_roles(*STAFF_ANALYTICS_ROLES)),
    db: Session = Depends(get_db),
) -> list[SavedReportResponse]:
    rows = (
        db.query(SavedReport)
        .filter((SavedReport.owner_id == current_user.id) | (SavedReport.is_shared.is_(True)))
        .order_by(SavedReport.created_at.desc())
        .all()
    )
    user_map = {u.id: u.full_name for u in db.query(User).all()}
    return [
        SavedReportResponse(
            id=r.id,
            owner_id=r.owner_id,
            owner_name=user_map.get(r.owner_id),
            name=r.name,
            report_type=r.report_type,
            description=r.description,
            filters=dict(r.filters or {}),
            is_shared=r.is_shared,
            last_run_at=r.last_run_at,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/reports", response_model=SavedReportResponse, status_code=status.HTTP_201_CREATED)
def create_saved_report(
    payload: SavedReportCreate,
    current_user: User = Depends(require_roles(*STAFF_ANALYTICS_ROLES)),
    db: Session = Depends(get_db),
) -> SavedReportResponse:
    r = reporting_service.create_saved_report(db, payload, owner_id=current_user.id)
    return SavedReportResponse(
        id=r.id,
        owner_id=r.owner_id,
        owner_name=current_user.full_name,
        name=r.name,
        report_type=r.report_type,
        description=r.description,
        filters=dict(r.filters or {}),
        is_shared=r.is_shared,
        last_run_at=r.last_run_at,
        created_at=r.created_at,
    )


@router.delete("/reports/{report_id}", response_model=MessageResponse)
def delete_saved_report(
    report_id: int,
    current_user: User = Depends(require_roles(*STAFF_ANALYTICS_ROLES)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    r = db.query(SavedReport).filter(SavedReport.id == report_id).first()
    if not r:
        raise NotFoundError("Saved report not found")
    if r.owner_id != current_user.id and RoleName.INSTITUTION_ADMIN.value not in current_user.role_names and RoleName.SUPER_ADMIN.value not in current_user.role_names:
        raise ForbiddenError("Only the report owner or an administrator can delete this report")
    db.delete(r)
    db.commit()
    return MessageResponse(message="Saved report deleted")


@router.get("/schedules", response_model=list[ReportScheduleResponse])
def list_report_schedules(
    _staff: User = Depends(require_roles(*STAFF_ANALYTICS_ROLES)),
    db: Session = Depends(get_db),
) -> list[ReportScheduleResponse]:
    rows = db.query(ReportSchedule).order_by(ReportSchedule.created_at.desc()).all()
    report_map = {r.id: r.name for r in db.query(SavedReport).all()}
    return [
        ReportScheduleResponse(
            id=s.id,
            saved_report_id=s.saved_report_id,
            saved_report_name=report_map.get(s.saved_report_id),
            frequency=s.frequency,
            export_format=s.export_format,
            recipients=list(s.recipients or []),
            is_active=s.is_active,
            next_run_at=s.next_run_at,
            last_status=s.last_status,
            created_at=s.created_at,
        )
        for s in rows
    ]


@router.post("/schedules", response_model=ReportScheduleResponse, status_code=status.HTTP_201_CREATED)
def create_report_schedule(
    payload: ReportScheduleCreate,
    current_user: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER, RoleName.FINANCIAL_AID_OFFICER)),
    db: Session = Depends(get_db),
) -> ReportScheduleResponse:
    s = reporting_service.create_report_schedule(db, payload, actor_id=current_user.id)
    r = db.query(SavedReport).filter(SavedReport.id == s.saved_report_id).first()
    return ReportScheduleResponse(
        id=s.id,
        saved_report_id=s.saved_report_id,
        saved_report_name=r.name if r else None,
        frequency=s.frequency,
        export_format=s.export_format,
        recipients=list(s.recipients or []),
        is_active=s.is_active,
        next_run_at=s.next_run_at,
        last_status=s.last_status,
        created_at=s.created_at,
    )


@router.delete("/schedules/{schedule_id}", response_model=MessageResponse)
def delete_report_schedule(
    schedule_id: int,
    _staff: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.ADMISSION_OFFICER)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    s = db.query(ReportSchedule).filter(ReportSchedule.id == schedule_id).first()
    if not s:
        raise NotFoundError("Report schedule not found")
    db.delete(s)
    db.commit()
    return MessageResponse(message="Report schedule removed")


@router.get("/export")
def export_report(
    dataset: Literal["applications", "programs", "leads", "financial_aid"] = Query("applications"),
    export_format: Literal["csv", "excel", "pdf"] = Query("csv", alias="format"),
    staff: User = Depends(require_roles(*STAFF_ANALYTICS_ROLES)),
    db: Session = Depends(get_db),
) -> Response:
    """Export live FERPA-safe datasets as real CSV, OOXML Excel (.xlsx), or PDF."""
    filename_base, headers, rows = reporting_service.build_export_rows(db, dataset)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    record_audit_log(
        db,
        "REPORT_EXPORT",
        "ReportExport",
        dataset,
        actor_id=staff.id,
        details={"format": export_format, "row_count": len(rows)},
    )
    db.commit()

    if export_format == "csv":
        content = reporting_service.render_csv(headers, rows)
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename_base}_{stamp}.csv"'},
        )
    if export_format == "excel":
        content = reporting_service.render_xlsx(dataset.title(), headers, rows)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename_base}_{stamp}.xlsx"'},
        )
    content = reporting_service.render_pdf(f"Nexgile-EduSage Report: {dataset.replace('_', ' ').title()}", headers, rows)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename_base}_{stamp}.pdf"'},
    )


@router.get("/ml-predictions")
def get_ml_predictions(
    _staff: User = Depends(
        require_roles(
            RoleName.INSTITUTION_ADMIN,
            RoleName.ADMISSION_OFFICER,
            RoleName.COUNSELOR,
            RoleName.RECRUITMENT_MANAGER,
        )
    ),
    db: Session = Depends(get_db),
) -> dict:
    """Return batch ML advisory predictions with transparent explanations."""
    return ml_service.generate_batch_predictions(db)


@router.get("/scholarship-recommendations")
def get_scholarship_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Recommend scholarships tailored to the logged-in student profile."""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise NotFoundError("No student profile found for this account")
    return ml_service.recommend_scholarships(db, student)
