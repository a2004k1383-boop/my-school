"""ORM models. Importing this package registers every table on ``Base.metadata``."""

from app.models.audit_log import AuditLog
from app.models.refresh_token import RefreshToken
from app.models.school import (
    AcademicYear,
    AcademicYearStatus,
    Announcement,
    Assignment,
    AttendanceRecord,
    AttendanceState,
    Enrolment,
    EnrolmentStatus,
    Grade,
    Lesson,
    ParentLink,
    Period,
    SchoolClass,
    Subject,
    Submission,
    SubmissionStatus,
    TeachingAssignment,
)
from app.models.user import Role, User

__all__ = [
    "AcademicYear",
    "AcademicYearStatus",
    "Announcement",
    "Assignment",
    "AttendanceRecord",
    "AttendanceState",
    "AuditLog",
    "Enrolment",
    "EnrolmentStatus",
    "Grade",
    "Lesson",
    "ParentLink",
    "Period",
    "RefreshToken",
    "Role",
    "SchoolClass",
    "Subject",
    "Submission",
    "SubmissionStatus",
    "TeachingAssignment",
    "User",
]
