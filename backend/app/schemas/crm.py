"""CRM, Campaign, Lead, Communication, Appointment, and Event schemas."""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.models.base import AppointmentStatus, CommunicationChannel, EventType, LeadStatus
from app.schemas.common import ORMBase, validate_phone


class CampaignCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=180)
    slug: str = Field(..., min_length=2, max_length=120)
    channel: str = Field(..., min_length=2, max_length=80)
    description: Optional[str] = None
    landing_page_headline: Optional[str] = Field(default=None, max_length=255)
    landing_page_content: Optional[str] = None
    budget: float = Field(default=0.0, ge=0)
    spent: float = Field(default=0.0, ge=0)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    target_leads: int = Field(default=100, ge=1)
    program_id: Optional[int] = None


class CampaignResponse(ORMBase):
    id: int
    name: str
    slug: str
    channel: str
    description: Optional[str] = None
    landing_page_headline: Optional[str] = None
    landing_page_content: Optional[str] = None
    budget: float
    spent: float
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    target_leads: int
    program_id: Optional[int] = None
    is_active: bool
    lead_count: int = 0
    converted_count: int = 0
    created_at: datetime


class LeadCreate(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=30)
    source: str = Field(default="Website", max_length=80)
    campaign_id: Optional[int] = None
    interested_program_id: Optional[int] = None
    gpa_estimate: Optional[float] = Field(default=None, ge=0.0, le=4.0)
    country: Optional[str] = Field(default=None, max_length=100)
    inquiry_message: Optional[str] = Field(default=None, max_length=3000)

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: Optional[str]) -> Optional[str]:
        return validate_phone(v)


class LeadUpdate(BaseModel):
    status: Optional[LeadStatus] = None
    assigned_counselor_id: Optional[int] = None
    lead_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    next_follow_up_at: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=3000)
    gpa_estimate: Optional[float] = Field(default=None, ge=0.0, le=4.0)


class LeadResponse(ORMBase):
    id: int
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    source: str
    campaign_id: Optional[int] = None
    campaign_name: Optional[str] = None
    interested_program_id: Optional[int] = None
    program_name: Optional[str] = None
    assigned_counselor_id: Optional[int] = None
    assigned_counselor_name: Optional[str] = None
    status: LeadStatus
    lead_score: float
    engagement_count: int
    gpa_estimate: Optional[float] = None
    country: Optional[str] = None
    inquiry_message: Optional[str] = None
    next_follow_up_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime


class CommunicationCreate(BaseModel):
    lead_id: Optional[int] = None
    student_user_id: Optional[int] = None
    channel: CommunicationChannel = CommunicationChannel.EMAIL
    recipient_email: Optional[EmailStr] = None
    recipient_phone: Optional[str] = Field(default=None, max_length=30)
    recipient_type: str = Field(default="STUDENT", max_length=32)
    subject: Optional[str] = Field(default=None, max_length=255)
    body: str = Field(..., min_length=1, max_length=5000)


class CommunicationResponse(ORMBase):
    id: int
    lead_id: Optional[int] = None
    student_user_id: Optional[int] = None
    sender_id: Optional[int] = None
    sender_name: Optional[str] = None
    channel: CommunicationChannel
    direction: str
    recipient_email: Optional[str] = None
    recipient_phone: Optional[str] = None
    recipient_type: str
    subject: Optional[str] = None
    body: str
    delivery_status: str
    provider: str
    sent_at: datetime


class AppointmentCreate(BaseModel):
    student_user_id: Optional[int] = None
    lead_id: Optional[int] = None
    counselor_id: int = Field(..., gt=0)
    title: str = Field(..., min_length=2, max_length=180)
    appointment_type: str = Field(default="ADVISING", max_length=64)
    scheduled_at: datetime
    duration_minutes: int = Field(default=30, ge=15, le=240)
    meeting_link: Optional[str] = Field(default=None, max_length=255)
    location: Optional[str] = Field(default=None, max_length=180)
    notes: Optional[str] = Field(default=None, max_length=2000)


class AppointmentUpdate(BaseModel):
    status: Optional[AppointmentStatus] = None
    scheduled_at: Optional[datetime] = None
    meeting_link: Optional[str] = None
    notes: Optional[str] = None


class AppointmentResponse(ORMBase):
    id: int
    student_user_id: Optional[int] = None
    student_name: Optional[str] = None
    lead_id: Optional[int] = None
    counselor_id: int
    counselor_name: Optional[str] = None
    title: str
    appointment_type: str
    scheduled_at: datetime
    duration_minutes: int
    meeting_link: Optional[str] = None
    location: Optional[str] = None
    status: AppointmentStatus
    notes: Optional[str] = None
    created_at: datetime


class EventCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = None
    event_type: EventType = EventType.VIRTUAL
    program_id: Optional[int] = None
    campaign_id: Optional[int] = None
    start_time: datetime
    end_time: datetime
    location: Optional[str] = Field(default=None, max_length=255)
    virtual_link: Optional[str] = Field(default=None, max_length=255)
    capacity: int = Field(default=100, ge=1, le=50000)
    is_published: bool = True

    @model_validator(mode="after")
    def validate_times(self) -> "EventCreate":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class EventRegistrationCreate(BaseModel):
    attendee_name: str = Field(..., min_length=1, max_length=180)
    attendee_email: EmailStr


class CheckInRequest(BaseModel):
    qr_code_token: str = Field(..., min_length=4, max_length=64)


class EventRegistrationResponse(ORMBase):
    id: int
    event_id: int
    attendee_name: str
    attendee_email: str
    qr_code_token: str
    checked_in: bool
    checked_in_at: Optional[datetime] = None
    reminder_sent: bool
    follow_up_notes: Optional[str] = None
    created_at: datetime


class EventResponse(ORMBase):
    id: int
    title: str
    description: Optional[str] = None
    event_type: EventType
    program_id: Optional[int] = None
    campaign_id: Optional[int] = None
    start_time: datetime
    end_time: datetime
    location: Optional[str] = None
    virtual_link: Optional[str] = None
    capacity: int
    is_published: bool
    registration_count: int = 0
    checked_in_count: int = 0
    created_at: datetime
