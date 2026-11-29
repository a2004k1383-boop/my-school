"""Response schemas for the role dashboards."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field

GradeStatus = Literal["excellent", "good", "needs_review"]
AttentionKind = Literal["grades", "attendance", "assignments"]


class GradeItem(BaseModel):
    subject: str
    score: float
    max_score: float
    percent: float
    status: GradeStatus
    recorded_at: datetime


class AssignmentItem(BaseModel):
    title: str
    subject: str
    due_at: datetime
    status: Literal["not_started", "in_progress", "submitted", "late", "pending"]
    progress: int


class LessonItem(BaseModel):
    starts_at: str
    subject: str
    teacher: str
    class_name: str
    room: str
    present: int | None = None
    total: int | None = None


class AnnouncementItem(BaseModel):
    title: str
    body: str
    published_at: datetime


class PersonRef(BaseModel):
    full_name: str
    class_name: str
    grade_level: int


class ParentStats(BaseModel):
    average: float | None
    attendance_rate: float | None
    missing_assignments: int
    upcoming_assignments: int


class ParentSummary(BaseModel):
    role: Literal["parent"] = "parent"
    child: PersonRef | None
    stats: ParentStats
    grades: list[GradeItem]
    upcoming: list[AssignmentItem]
    announcements: list[AnnouncementItem]


class StudentStats(BaseModel):
    average: float | None
    pending_assignments: int
    attendance_rate: float | None
    announcements: int


class SubjectProgress(BaseModel):
    subject: str
    percent: int


class StudentSummary(BaseModel):
    role: Literal["student"] = "student"
    student: PersonRef | None
    stats: StudentStats
    schedule: list[LessonItem]
    assignments: list[AssignmentItem]
    progress: list[SubjectProgress]
    announcements: list[AnnouncementItem]


class TeacherStats(BaseModel):
    classes_today: int
    students: int
    to_grade: int
    attendance_rate: float | None


class GradingItem(BaseModel):
    title: str
    class_name: str
    count: int
    due_at: datetime


class AttentionItem(BaseModel):
    name: str
    kind: AttentionKind
    value: float | None
    count: int


class TeacherSummary(BaseModel):
    role: Literal["teacher"] = "teacher"
    stats: TeacherStats
    today_classes: list[LessonItem]
    to_grade: list[GradingItem]
    attention: list[AttentionItem]


DashboardSummary = Annotated[
    ParentSummary | StudentSummary | TeacherSummary,
    Field(discriminator="role"),
]
