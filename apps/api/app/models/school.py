"""School structure and the facts the role dashboards read.

The structure follows F-003: one academic year holds classes and periods; a
student is enrolled in one class per year; parents are linked to students; and a
teaching assignment names the teacher of one subject in one class, which is the
authoring scope every other feature consumes.

Grades, submissions and attendance keep referencing the *enrolment* row
(``enrolments.id``) so a historical year is preserved when a student moves up.
"""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.user import utcnow


class AcademicYearStatus(enum.StrEnum):
    planned = "planned"
    active = "active"
    archived = "archived"


class AcademicYear(Base):
    """A school year such as «۱۴۰۴–۱۴۰۵». Exactly one row is active."""

    __tablename__ = "academic_years"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    starts_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    ends_on: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[AcademicYearStatus] = mapped_column(
        SAEnum(AcademicYearStatus, native_enum=False, length=16, validate_strings=True),
        nullable=False,
        default=AcademicYearStatus.planned,
        index=True,
    )


class Period(Base):
    """A lesson period inside one academic year, e.g. 08:00–08:45."""

    __tablename__ = "periods"
    __table_args__ = (
        UniqueConstraint("academic_year_id", "number", name="uq_periods_year_number"),
        CheckConstraint("number between 1 and 8", name="ck_periods_number"),
        CheckConstraint("starts_at < ends_at", name="ck_periods_times"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("academic_years.id", ondelete="CASCADE"), nullable=False, index=True
    )
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    starts_at: Mapped[str] = mapped_column(String(5), nullable=False)
    ends_at: Mapped[str] = mapped_column(String(5), nullable=False)


class SchoolClass(Base):
    """A class of students, e.g. «نهم — الف», inside one academic year."""

    __tablename__ = "classes"
    __table_args__ = (
        UniqueConstraint("academic_year_id", "name", name="uq_classes_year_name"),
        CheckConstraint("grade_level between 1 and 12", name="ck_classes_grade_level"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    grade_level: Mapped[int] = mapped_column(Integer, nullable=False)
    room: Mapped[str | None] = mapped_column(String(30), nullable=True)
    # A teacher may be the homeroom teacher of a class they do not teach a subject in.
    homeroom_teacher_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)


class TeachingAssignment(Base):
    """One subject taught to one class by one teacher (F-003 authoring scope)."""

    __tablename__ = "teaching_assignments"
    __table_args__ = (
        UniqueConstraint(
            "class_id", "subject_id", name="uq_teaching_assignments_class_subject"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    class_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("classes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    teacher_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )


class EnrolmentStatus(enum.StrEnum):
    active = "active"
    left = "left"


class Enrolment(Base):
    """A student's enrolment in one class for one academic year.

    ``student_no`` lives here (not on the user) because it is assigned per year
    and the roster endpoint needs it without a second join.
    """

    __tablename__ = "enrolments"
    __table_args__ = (
        UniqueConstraint(
            "student_user_id", "academic_year_id", name="uq_enrolments_student_year"
        ),
        UniqueConstraint(
            "academic_year_id", "student_no", name="uq_enrolments_year_student_no"
        ),
        CheckConstraint("status in ('active', 'left')", name="ck_enrolments_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    class_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("classes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("academic_years.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_no: Mapped[str] = mapped_column(String(20), nullable=False)
    enrolled_on: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    status: Mapped[EnrolmentStatus] = mapped_column(
        SAEnum(EnrolmentStatus, native_enum=False, length=16, validate_strings=True),
        nullable=False,
        default=EnrolmentStatus.active,
    )


class ParentLink(Base):
    """A parent account linked to a child account."""

    __tablename__ = "parent_links"
    __table_args__ = (
        UniqueConstraint(
            "parent_user_id", "student_user_id", name="uq_parent_links_pair"
        ),
        CheckConstraint(
            "relationship in ('mother', 'father', 'guardian')",
            name="ck_parent_links_relationship",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    parent_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    relationship: Mapped[str] = mapped_column(String(16), nullable=False, default="guardian")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Grade(Base):
    __tablename__ = "grades"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("enrolments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # ``title`` names the assessment («آزمون فصل ۲»); legacy demo rows have none.
    title: Mapped[str | None] = mapped_column(String(150), nullable=True)
    score: Mapped[float] = mapped_column(Numeric(4, 2), nullable=False)
    max_score: Mapped[float] = mapped_column(Numeric(4, 2), nullable=False, default=20)
    weight: Mapped[float] = mapped_column(Numeric(4, 2), nullable=False, default=1)
    term: Mapped[str] = mapped_column(String(20), nullable=False)
    assessment_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    recorded_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # ``None`` means a draft: visible to the recording teacher only.
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Assignment(Base):
    __tablename__ = "assignments"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Named ``course_id`` for API compatibility; it references a teaching assignment.
    course_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teaching_assignments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    # ``None`` means a draft: visible to the authoring teacher only.
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )


class SubmissionStatus(enum.StrEnum):
    not_started = "not_started"
    in_progress = "in_progress"
    submitted = "submitted"
    late = "late"


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (
        UniqueConstraint("assignment_id", "student_id", name="uq_submissions_assignment_student"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    assignment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("assignments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("enrolments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[SubmissionStatus] = mapped_column(
        SAEnum(SubmissionStatus, native_enum=False, length=16, validate_strings=True),
        nullable=False,
        default=SubmissionStatus.not_started,
    )
    progress: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Lesson(Base):
    """A weekly timetable slot. ``weekday`` is 0 for Saturday (Iranian week)."""

    __tablename__ = "lessons"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    course_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teaching_assignments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    weekday: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    starts_at: Mapped[str] = mapped_column(String(5), nullable=False)
    room: Mapped[str] = mapped_column(String(30), nullable=False)


class Announcement(Base):
    __tablename__ = "announcements"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    audience: Mapped[str] = mapped_column(String(16), nullable=False, default="class")
    # Class-targeted announcements (F-006); legacy rows may target a role instead.
    class_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("classes.id", ondelete="CASCADE"), nullable=True, index=True
    )
    author_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # ``None`` means a draft: visible to the author only.
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )


class AttendanceState(enum.StrEnum):
    present = "present"
    absent = "absent"
    late = "late"


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint("student_id", "on_date", name="uq_attendance_student_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("enrolments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    on_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[AttendanceState] = mapped_column(
        SAEnum(AttendanceState, native_enum=False, length=16, validate_strings=True),
        nullable=False,
    )
