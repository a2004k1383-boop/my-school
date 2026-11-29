"""ORM models. Importing this package registers every table on ``Base.metadata``."""

from app.models.audit_log import AuditLog
from app.models.refresh_token import RefreshToken
from app.models.school import (
    Announcement,
    Assignment,
    AttendanceRecord,
    AttendanceState,
    ClassGroup,
    Course,
    Grade,
    Lesson,
    Student,
    Subject,
    Submission,
    SubmissionStatus,
)
from app.models.user import Role, User

__all__ = [
    "Announcement",
    "Assignment",
    "AttendanceRecord",
    "AttendanceState",
    "AuditLog",
    "ClassGroup",
    "Course",
    "Grade",
    "Lesson",
    "RefreshToken",
    "Role",
    "Student",
    "Subject",
    "Submission",
    "SubmissionStatus",
    "User",
]
