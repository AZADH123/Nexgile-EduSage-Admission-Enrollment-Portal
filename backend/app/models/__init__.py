"""Export all ORM models for SQLAlchemy relationship resolution and Alembic discovery."""

from app.models.auth import AuditLog, PasswordResetToken, Role, User, UserRole
from app.models.academic import (
    AdmissionCycle,
    Department,
    Institution,
    Program,
    Student,
    Transcript,
)
from app.models.application import (
    Application,
    ApplicationAnswer,
    Document,
    DocumentVerification,
)
from app.models.review import (
    AdmissionDecision,
    AdmissionRubric,
    Appeal,
    CommitteeVote,
    EnrollmentRecord,
    ReviewAssignment,
    ReviewComment,
    Reviewer,
    ReviewScore,
)
from app.models.crm import (
    Appointment,
    Campaign,
    Communication,
    Event,
    EventRegistration,
    Lead,
)
from app.models.financial import (
    FinancialAidAward,
    Scholarship,
    ScholarshipApplication,
)
from app.models.engagement import (
    ChatConversation,
    ChatMessage,
    KnowledgeDocument,
    Notification,
)
from app.models.analytics import (
    Cohort,
    EnrollmentForecast,
    ReportSchedule,
    SavedReport,
)

__all__ = [
    "User",
    "Role",
    "UserRole",
    "PasswordResetToken",
    "AuditLog",
    "Institution",
    "Department",
    "Program",
    "AdmissionCycle",
    "Student",
    "Transcript",
    "Application",
    "ApplicationAnswer",
    "Document",
    "DocumentVerification",
    "Reviewer",
    "AdmissionRubric",
    "ReviewAssignment",
    "ReviewScore",
    "ReviewComment",
    "CommitteeVote",
    "AdmissionDecision",
    "Appeal",
    "EnrollmentRecord",
    "Campaign",
    "Lead",
    "Communication",
    "Appointment",
    "Event",
    "EventRegistration",
    "Scholarship",
    "ScholarshipApplication",
    "FinancialAidAward",
    "Notification",
    "ChatConversation",
    "ChatMessage",
    "KnowledgeDocument",
    "Cohort",
    "EnrollmentForecast",
    "SavedReport",
    "ReportSchedule",
]
