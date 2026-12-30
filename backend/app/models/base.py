"""Shared ORM mixins and domain enumerations."""

from datetime import datetime, timezone
import enum

from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class TimestampMixin:
    """Adds created_at and updated_at audit columns."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
        nullable=False,
    )


class RoleName(str, enum.Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    INSTITUTION_ADMIN = "INSTITUTION_ADMIN"
    ADMISSION_OFFICER = "ADMISSION_OFFICER"
    REVIEWER = "REVIEWER"
    COUNSELOR = "COUNSELOR"
    FINANCIAL_AID_OFFICER = "FINANCIAL_AID_OFFICER"
    RECRUITMENT_MANAGER = "RECRUITMENT_MANAGER"
    STUDENT = "STUDENT"


class ApplicationStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    DOCUMENT_VERIFICATION = "DOCUMENT_VERIFICATION"
    UNDER_REVIEW = "UNDER_REVIEW"
    COMMITTEE_REVIEW = "COMMITTEE_REVIEW"
    DECISION_PENDING = "DECISION_PENDING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    WAITLISTED = "WAITLISTED"
    WITHDRAWN = "WITHDRAWN"
    ENROLLED = "ENROLLED"


# Valid application lifecycle state machine
ALLOWED_APPLICATION_TRANSITIONS: dict[ApplicationStatus, set[ApplicationStatus]] = {
    ApplicationStatus.DRAFT: {ApplicationStatus.SUBMITTED, ApplicationStatus.WITHDRAWN},
    ApplicationStatus.SUBMITTED: {
        ApplicationStatus.DOCUMENT_VERIFICATION,
        ApplicationStatus.UNDER_REVIEW,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.DOCUMENT_VERIFICATION: {
        ApplicationStatus.UNDER_REVIEW,
        ApplicationStatus.SUBMITTED,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.UNDER_REVIEW: {
        ApplicationStatus.COMMITTEE_REVIEW,
        ApplicationStatus.DECISION_PENDING,
        ApplicationStatus.DOCUMENT_VERIFICATION,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.COMMITTEE_REVIEW: {
        ApplicationStatus.DECISION_PENDING,
        ApplicationStatus.ACCEPTED,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WAITLISTED,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.DECISION_PENDING: {
        ApplicationStatus.ACCEPTED,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WAITLISTED,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.WAITLISTED: {
        ApplicationStatus.ACCEPTED,
        ApplicationStatus.REJECTED,
        ApplicationStatus.DECISION_PENDING,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.ACCEPTED: {ApplicationStatus.ENROLLED, ApplicationStatus.WITHDRAWN},
    ApplicationStatus.REJECTED: {ApplicationStatus.DECISION_PENDING},  # via approved appeal
    ApplicationStatus.WITHDRAWN: set(),
    ApplicationStatus.ENROLLED: set(),
}


class DocumentType(str, enum.Enum):
    TRANSCRIPT = "TRANSCRIPT"
    RECOMMENDATION_LETTER = "RECOMMENDATION_LETTER"
    CERTIFICATE = "CERTIFICATE"
    IDENTITY_PROOF = "IDENTITY_PROOF"
    STATEMENT_OF_PURPOSE = "STATEMENT_OF_PURPOSE"
    RESUME = "RESUME"
    TEST_SCORE = "TEST_SCORE"
    FINANCIAL_DOCUMENT = "FINANCIAL_DOCUMENT"
    OTHER = "OTHER"


class VerificationStatus(str, enum.Enum):
    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"
    NEEDS_RESUBMISSION = "NEEDS_RESUBMISSION"


class ReviewAssignmentStatus(str, enum.Enum):
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    RECUSED = "RECUSED"


class RecommendationType(str, enum.Enum):
    STRONG_ADMIT = "STRONG_ADMIT"
    ADMIT = "ADMIT"
    WAITLIST = "WAITLIST"
    DENY = "DENY"


class DecisionType(str, enum.Enum):
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    WAITLISTED = "WAITLISTED"


class AppealStatus(str, enum.Enum):
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    DENIED = "DENIED"


class FeeStatus(str, enum.Enum):
    UNPAID = "UNPAID"
    PAID = "PAID"
    WAIVED = "WAIVED"
    REFUNDED = "REFUNDED"


class DepositStatus(str, enum.Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    WAIVED = "WAIVED"


class LeadStatus(str, enum.Enum):
    NEW = "NEW"
    CONTACTED = "CONTACTED"
    QUALIFIED = "QUALIFIED"
    NURTURING = "NURTURING"
    APPLIED = "APPLIED"
    ENROLLED = "ENROLLED"
    LOST = "LOST"


class CommunicationChannel(str, enum.Enum):
    EMAIL = "EMAIL"
    SMS = "SMS"
    PHONE = "PHONE"
    IN_APP = "IN_APP"
    PORTAL_MESSAGE = "PORTAL_MESSAGE"


class AppointmentStatus(str, enum.Enum):
    SCHEDULED = "SCHEDULED"
    CONFIRMED = "CONFIRMED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    NO_SHOW = "NO_SHOW"


class EventType(str, enum.Enum):
    VIRTUAL = "VIRTUAL"
    CAMPUS = "CAMPUS"
    HYBRID = "HYBRID"
    INTERVIEW = "INTERVIEW"


class ScholarshipApplicationStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    UNDER_VERIFICATION = "UNDER_VERIFICATION"
    APPROVED = "APPROVED"
    DENIED = "DENIED"
    APPEALED = "APPEALED"
