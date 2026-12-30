"""CRM Leads, Recruitment Campaigns, Landing Page Capture, and Conversion Funnel routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, require_roles
from app.core.database import get_db
from app.core.exceptions import ConflictError, NotFoundError
from app.models.academic import Program
from app.models.auth import User
from app.models.base import LeadStatus, RoleName
from app.models.crm import Campaign, Lead
from app.schemas.common import PaginatedResponse
from app.schemas.crm import (
    CampaignCreate,
    CampaignResponse,
    LeadCreate,
    LeadResponse,
    LeadUpdate,
)
from app.services.common import build_pagination_meta, record_audit_log

router = APIRouter(prefix="/leads", tags=["CRM Leads & Campaigns"])


def _compute_initial_lead_score(payload: LeadCreate) -> float:
    score = 35.0
    if payload.gpa_estimate:
        if payload.gpa_estimate >= 3.7:
            score += 30
        elif payload.gpa_estimate >= 3.3:
            score += 20
        elif payload.gpa_estimate >= 3.0:
            score += 10
    if payload.interested_program_id:
        score += 10
    if payload.phone:
        score += 5
    if payload.inquiry_message and len(payload.inquiry_message) > 25:
        score += 10
    if payload.source.lower() in {"campus visit", "referral", "webinar"}:
        score += 10
    return min(100.0, score)


def _serialize_lead(lead: Lead, prog_map: dict[int, str], user_map: dict[int, str], camp_map: dict[int, str]) -> LeadResponse:
    return LeadResponse(
        id=lead.id,
        first_name=lead.first_name,
        last_name=lead.last_name,
        email=lead.email,
        phone=lead.phone,
        source=lead.source,
        campaign_id=lead.campaign_id,
        campaign_name=camp_map.get(lead.campaign_id) if lead.campaign_id else None,
        interested_program_id=lead.interested_program_id,
        program_name=prog_map.get(lead.interested_program_id) if lead.interested_program_id else None,
        assigned_counselor_id=lead.assigned_counselor_id,
        assigned_counselor_name=user_map.get(lead.assigned_counselor_id) if lead.assigned_counselor_id else None,
        status=lead.status,
        lead_score=lead.lead_score,
        engagement_count=lead.engagement_count,
        gpa_estimate=lead.gpa_estimate,
        country=lead.country,
        inquiry_message=lead.inquiry_message,
        next_follow_up_at=lead.next_follow_up_at,
        notes=lead.notes,
        created_at=lead.created_at,
    )


@router.get("/campaigns", response_model=list[CampaignResponse])
def list_campaigns(db: Session = Depends(get_db)) -> list[CampaignResponse]:
    """List recruitment campaigns with lead & conversion stats."""
    campaigns = db.query(Campaign).order_by(Campaign.created_at.desc()).all()
    lead_counts = dict(db.query(Lead.campaign_id, func.count(Lead.id)).group_by(Lead.campaign_id).all())
    conv_counts = dict(
        db.query(Lead.campaign_id, func.count(Lead.id))
        .filter(Lead.status.in_([LeadStatus.APPLIED, LeadStatus.ENROLLED]))
        .group_by(Lead.campaign_id)
        .all()
    )
    return [
        CampaignResponse(
            id=c.id,
            name=c.name,
            slug=c.slug,
            channel=c.channel,
            description=c.description,
            landing_page_headline=c.landing_page_headline,
            landing_page_content=c.landing_page_content,
            budget=float(c.budget),
            spent=float(c.spent),
            start_date=c.start_date,
            end_date=c.end_date,
            target_leads=c.target_leads,
            program_id=c.program_id,
            is_active=c.is_active,
            lead_count=lead_counts.get(c.id, 0),
            converted_count=conv_counts.get(c.id, 0),
            created_at=c.created_at,
        )
        for c in campaigns
    ]


@router.post("/campaigns", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
def create_campaign(
    payload: CampaignCreate,
    staff: User = Depends(require_roles(RoleName.INSTITUTION_ADMIN, RoleName.RECRUITMENT_MANAGER, RoleName.ADMISSION_OFFICER)),
    db: Session = Depends(get_db),
) -> CampaignResponse:
    if db.query(Campaign).filter(Campaign.slug == payload.slug).first():
        raise ConflictError("Campaign slug already exists")
    camp = Campaign(**payload.model_dump())
    db.add(camp)
    record_audit_log(db, "CAMPAIGN_CREATE", "Campaign", None, actor_id=staff.id, details={"slug": payload.slug})
    db.commit()
    db.refresh(camp)
    return CampaignResponse(
        id=camp.id,
        name=camp.name,
        slug=camp.slug,
        channel=camp.channel,
        description=camp.description,
        landing_page_headline=camp.landing_page_headline,
        landing_page_content=camp.landing_page_content,
        budget=float(camp.budget),
        spent=float(camp.spent),
        start_date=camp.start_date,
        end_date=camp.end_date,
        target_leads=camp.target_leads,
        program_id=camp.program_id,
        is_active=camp.is_active,
        created_at=camp.created_at,
    )


@router.get("/funnel")
def get_conversion_funnel(
    _staff: User = Depends(
        require_roles(
            RoleName.INSTITUTION_ADMIN,
            RoleName.ADMISSION_OFFICER,
            RoleName.RECRUITMENT_MANAGER,
            RoleName.COUNSELOR,
        )
    ),
    db: Session = Depends(get_db),
) -> dict:
    """Return recruitment lead conversion funnel metrics by stage and source."""
    by_status = {st.value: 0 for st in LeadStatus}
    for st, cnt in db.query(Lead.status, func.count(Lead.id)).group_by(Lead.status).all():
        by_status[st.value] = cnt
    by_source = [
        {"source": src, "count": cnt}
        for src, cnt in db.query(Lead.source, func.count(Lead.id)).group_by(Lead.source).all()
    ]
    total = sum(by_status.values())
    return {
        "total_leads": total,
        "stages": [
            {"stage": "New Inquiries", "count": total},
            {"stage": "Contacted", "count": total - by_status["NEW"] - by_status["LOST"]},
            {"stage": "Qualified", "count": by_status["QUALIFIED"] + by_status["NURTURING"] + by_status["APPLIED"] + by_status["ENROLLED"]},
            {"stage": "Applied", "count": by_status["APPLIED"] + by_status["ENROLLED"]},
            {"stage": "Enrolled", "count": by_status["ENROLLED"]},
        ],
        "by_status": by_status,
        "by_source": by_source,
    }


@router.post("/capture", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
def public_lead_capture(payload: LeadCreate, db: Session = Depends(get_db)) -> LeadResponse:
    """Public inquiry / landing-page lead capture form endpoint."""
    lead = Lead(
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        email=payload.email.lower(),
        phone=payload.phone,
        source=payload.source,
        campaign_id=payload.campaign_id,
        interested_program_id=payload.interested_program_id,
        gpa_estimate=payload.gpa_estimate,
        country=payload.country,
        inquiry_message=payload.inquiry_message,
        lead_score=_compute_initial_lead_score(payload),
        status=LeadStatus.NEW,
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    prog_map = {p.id: p.name for p in db.query(Program).all()}
    camp_map = {c.id: c.name for c in db.query(Campaign).all()}
    return _serialize_lead(lead, prog_map, {}, camp_map)


@router.get("", response_model=PaginatedResponse[LeadResponse])
def list_leads(
    status_filter: Optional[LeadStatus] = Query(None, alias="status"),
    source: Optional[str] = Query(None),
    counselor_id: Optional[int] = Query(None),
    pagination: PaginationParams = Depends(),
    _staff: User = Depends(
        require_roles(
            RoleName.INSTITUTION_ADMIN,
            RoleName.ADMISSION_OFFICER,
            RoleName.COUNSELOR,
            RoleName.RECRUITMENT_MANAGER,
        )
    ),
    db: Session = Depends(get_db),
) -> PaginatedResponse[LeadResponse]:
    q = db.query(Lead)
    if status_filter:
        q = q.filter(Lead.status == status_filter)
    if source:
        q = q.filter(Lead.source.ilike(source))
    if counselor_id:
        q = q.filter(Lead.assigned_counselor_id == counselor_id)
    if pagination.search:
        pat = f"%{pagination.search}%"
        q = q.filter(or_(Lead.first_name.ilike(pat), Lead.last_name.ilike(pat), Lead.email.ilike(pat)))
    total = q.count()
    items = q.order_by(Lead.lead_score.desc(), Lead.created_at.desc()).offset(pagination.offset).limit(pagination.page_size).all()
    prog_map = {p.id: p.name for p in db.query(Program).all()}
    camp_map = {c.id: c.name for c in db.query(Campaign).all()}
    user_map = {u.id: u.full_name for u in db.query(User).all()}
    return PaginatedResponse(
        items=[_serialize_lead(l, prog_map, user_map, camp_map) for l in items],
        meta=build_pagination_meta(pagination.page, pagination.page_size, total),
    )


@router.patch("/{lead_id}", response_model=LeadResponse)
def update_lead(
    lead_id: int,
    payload: LeadUpdate,
    staff: User = Depends(
        require_roles(
            RoleName.INSTITUTION_ADMIN,
            RoleName.ADMISSION_OFFICER,
            RoleName.COUNSELOR,
            RoleName.RECRUITMENT_MANAGER,
        )
    ),
    db: Session = Depends(get_db),
) -> LeadResponse:
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise NotFoundError("Lead not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(lead, k, v)
    record_audit_log(db, "LEAD_UPDATE", "Lead", lead.id, actor_id=staff.id)
    db.commit()
    db.refresh(lead)
    prog_map = {p.id: p.name for p in db.query(Program).all()}
    camp_map = {c.id: c.name for c in db.query(Campaign).all()}
    user_map = {u.id: u.full_name for u in db.query(User).all()}
    return _serialize_lead(lead, prog_map, user_map, camp_map)
