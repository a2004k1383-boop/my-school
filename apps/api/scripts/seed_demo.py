"""Seed demo users and school data for local development.

The data follows the F-003 structure: one active academic year with periods,
one class, teaching assignments, student enrolments and parent links.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import SessionLocal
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

DEMO_PASSWORD = "Demo1234"
TERM = "1404-1"
CLASS_NAME = "نهم — الف"
YEAR_TITLE = "۱۴۰۴–۱۴۰۵"
YEAR_STARTS = date(2025, 9, 23)
YEAR_ENDS = date(2026, 6, 20)

DEMO_USERS: list[tuple[str, str, Role]] = [
    ("parent@demo.example.com", "مریم احمدی", Role.parent),
    ("student@demo.example.com", "علی احمدی", Role.student),
    ("teacher@demo.example.com", "رضا کریمی", Role.teacher),
    ("teacher2@demo.example.com", "زهرا رضایی", Role.teacher),
    ("teacher3@demo.example.com", "فاطمه موسوی", Role.teacher),
    ("sara@demo.example.com", "سارا محمدی", Role.student),
    ("amir@demo.example.com", "امیر حسینی", Role.student),
    ("negar@demo.example.com", "نگار رستمی", Role.student),
    ("reza@demo.example.com", "رضا شریفی", Role.student),
    ("mina@demo.example.com", "مینا کاظمی", Role.student),
    ("hossein@demo.example.com", "حسین نادری", Role.student),
    ("zahra@demo.example.com", "زهرا اکبری", Role.student),
]

SUBJECTS = ["ریاضی", "علوم تجربی", "ادبیات فارسی", "مطالعات اجتماعی", "زبان انگلیسی"]

# subject, teacher email
TEACHING_ASSIGNMENTS: list[tuple[str, str]] = [
    ("ریاضی", "teacher@demo.example.com"),
    ("علوم تجربی", "teacher@demo.example.com"),
    ("ادبیات فارسی", "teacher3@demo.example.com"),
    ("مطالعات اجتماعی", "teacher2@demo.example.com"),
    ("زبان انگلیسی", "teacher3@demo.example.com"),
]

PERIODS = [("08:00", "08:45"), ("09:00", "09:45"), ("10:00", "10:45"), ("11:00", "11:45")]

LESSON_TIMES = ["08:00", "09:30", "11:00", "12:30", "14:00"]

# email, full name, student number, guardian email, scores per SUBJECTS
STUDENTS: list[tuple[str, str, str, str | None, list[float]]] = [
    (
        "student@demo.example.com",
        "علی احمدی",
        "99001",
        "parent@demo.example.com",
        [19.5, 18, 17.5, 18.5, 19],
    ),
    ("sara@demo.example.com", "سارا محمدی", "99002", None, [12, 15, 16, 14, 17]),
    ("amir@demo.example.com", "امیر حسینی", "99003", None, [16, 14.5, 15, 13, 15.5]),
    ("negar@demo.example.com", "نگار رستمی", "99004", None, [17, 17.5, 16.5, 18, 17]),
    ("reza@demo.example.com", "رضا شریفی", "99005", None, [15, 16, 14, 15.5, 16]),
    ("mina@demo.example.com", "مینا کاظمی", "99006", None, [18.5, 19, 18, 19.5, 20]),
    ("hossein@demo.example.com", "حسین نادری", "99007", None, [14, 13, 15, 12, 14.5]),
    ("zahra@demo.example.com", "زهرا اکبری", "99008", None, [19, 18.5, 19.5, 18, 19]),
]

# subject, title, days from now
ASSIGNMENTS: list[tuple[str, str, int]] = [
    ("ریاضی", "تمرین فصل ۵ ریاضی", -1),
    ("علوم تجربی", "گزارش آزمایش علوم", 2),
    ("ادبیات فارسی", "خلاصه درس ۴ ادبیات", 4),
    ("مطالعات اجتماعی", "پرسش‌های درس ۳", 6),
]

# student number -> (status, progress)
ALI_SUBMISSIONS: dict[str, tuple[SubmissionStatus, int]] = {
    "تمرین فصل ۵ ریاضی": (SubmissionStatus.in_progress, 40),
    "گزارش آزمایش علوم": (SubmissionStatus.submitted, 100),
    "خلاصه درس ۴ ادبیات": (SubmissionStatus.not_started, 0),
}

ABSENCES = {"99002": 4, "99003": 3, "99007": 3}
ABSENCE_DAYS = (3, 8, 13, 18)

ANNOUNCEMENTS = [
    (
        "جلسه اولیا و مربیان",
        "جلسه اولیا و مربیان پایه نهم شنبه ساعت ۱۶ در سالن اجتماعات مدرسه برگزار می‌شود.",
    ),
    (
        "اردوی علمی پایه نهم",
        "اردوی علمی پایه نهم چهارشنبه برگزار می‌شود؛ ثبت‌نام تا دوشنبه در دفتر مدرسه.",
    ),
]


async def _ensure_users(session) -> dict[str, User]:
    users: dict[str, User] = {}
    for email, full_name, role in DEMO_USERS:
        user = await session.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                email=email,
                full_name=full_name,
                role=role,
                password_hash=hash_password(DEMO_PASSWORD),
            )
            session.add(user)
            await session.flush()
        users[email] = user
    return users


async def _ensure_year(session) -> AcademicYear:
    year = await session.scalar(
        select(AcademicYear).where(AcademicYear.title == YEAR_TITLE)
    )
    if year is None:
        year = AcademicYear(
            title=YEAR_TITLE,
            starts_on=YEAR_STARTS,
            ends_on=YEAR_ENDS,
            status=AcademicYearStatus.active,
        )
        session.add(year)
        await session.flush()
        for number, (starts_at, ends_at) in enumerate(PERIODS, start=1):
            session.add(
                Period(
                    academic_year_id=year.id,
                    number=number,
                    starts_at=starts_at,
                    ends_at=ends_at,
                )
            )
    return year


async def seed_school(session, users: dict[str, User]) -> None:
    year = await _ensure_year(session)
    existing = await session.scalar(select(SchoolClass).where(SchoolClass.name == CLASS_NAME))
    if existing is not None:
        return

    class_group = SchoolClass(
        academic_year_id=year.id,
        name=CLASS_NAME,
        grade_level=9,
        room="کلاس ۲۰۱",
        homeroom_teacher_id=users["teacher@demo.example.com"].id,
    )
    session.add(class_group)

    subjects = {name: Subject(name=name) for name in SUBJECTS}
    session.add_all(subjects.values())
    await session.flush()

    assignments: dict[str, TeachingAssignment] = {}
    for subject_name, teacher_email in TEACHING_ASSIGNMENTS:
        teaching = TeachingAssignment(
            class_id=class_group.id,
            subject_id=subjects[subject_name].id,
            teacher_user_id=users[teacher_email].id,
        )
        session.add(teaching)
        assignments[subject_name] = teaching
    await session.flush()

    for subject_index, subject_name in enumerate(SUBJECTS):
        for weekday in range(7):
            session.add(
                Lesson(
                    course_id=assignments[subject_name].id,
                    weekday=weekday,
                    starts_at=LESSON_TIMES[subject_index],
                    room=class_group.room or "",
                )
            )

    enrolments: dict[str, Enrolment] = {}
    for email, _full_name, student_no, guardian_email, scores in STUDENTS:
        enrolment = Enrolment(
            student_user_id=users[email].id,
            class_id=class_group.id,
            academic_year_id=year.id,
            student_no=student_no,
            enrolled_on=YEAR_STARTS,
            status=EnrolmentStatus.active,
        )
        session.add(enrolment)
        if guardian_email is not None:
            session.add(
                ParentLink(
                    parent_user_id=users[guardian_email].id,
                    student_user_id=users[email].id,
                    relationship="guardian",
                )
            )
        await session.flush()
        enrolments[student_no] = enrolment

        for offset, score in enumerate(scores):
            session.add(
                Grade(
                    student_id=enrolment.id,
                    subject_id=subjects[SUBJECTS[offset]].id,
                    title=f"آزمون {SUBJECTS[offset]}",
                    score=score,
                    max_score=20,
                    weight=1,
                    term=TERM,
                    assessment_on=YEAR_STARTS + timedelta(days=offset * 3 + 2),
                    recorded_by=users[
                        TEACHING_ASSIGNMENTS[offset][1]
                    ].id,
                    published_at=datetime.now(UTC) - timedelta(days=offset * 3 + 2),
                    recorded_at=datetime.now(UTC) - timedelta(days=offset * 3 + 2),
                )
            )

    pending_assignments: dict[str, Assignment] = {}
    now = datetime.now(UTC)
    for subject_name, title, offset in ASSIGNMENTS:
        assignment = Assignment(
            course_id=assignments[subject_name].id,
            title=title,
            due_at=now + timedelta(days=offset),
            published_at=now - timedelta(days=5),
        )
        session.add(assignment)
        pending_assignments[title] = assignment
    await session.flush()

    for student_no, enrolment in enrolments.items():
        for title, assignment in pending_assignments.items():
            if student_no == "99001" and title in ALI_SUBMISSIONS:
                status, progress = ALI_SUBMISSIONS[title]
            elif student_no in {"99002", "99007"}:
                status, progress = SubmissionStatus.not_started, 0
            elif student_no == "99003":
                status, progress = SubmissionStatus.in_progress, 30
            else:
                status, progress = SubmissionStatus.submitted, 100
            session.add(
                Submission(
                    assignment_id=assignment.id,
                    student_id=enrolment.id,
                    status=status,
                    progress=progress,
                    submitted_at=(
                        now - timedelta(days=1)
                        if status is SubmissionStatus.submitted
                        else None
                    ),
                )
            )

    timezone = ZoneInfo(get_settings().school_timezone)
    today = datetime.now(timezone).date()
    for day_offset in range(21):
        day: date = today - timedelta(days=day_offset)
        if day.weekday() == 4:  # Friday is a weekend day
            continue
        for student_no, enrolment in enrolments.items():
            limit = ABSENCES.get(student_no, 1)
            status = (
                AttendanceState.absent
                if day_offset in ABSENCE_DAYS[:limit]
                else AttendanceState.present
            )
            session.add(
                AttendanceRecord(student_id=enrolment.id, on_date=day, status=status)
            )

    for index, (title, body) in enumerate(ANNOUNCEMENTS):
        session.add(
            Announcement(
                title=title,
                body=body,
                audience="class",
                class_id=class_group.id,
                author_id=users["teacher@demo.example.com"].id,
                published_at=now - timedelta(days=index * 2 + 1),
            )
        )


async def seed() -> None:
    settings = get_settings()
    if settings.is_production:
        raise SystemExit("Refusing to seed demo data in production")

    async with SessionLocal() as session:
        users = await _ensure_users(session)
        await seed_school(session, users)
        await session.commit()

    print(f"Seeded {len(DEMO_USERS)} demo users and demo school data (password: {DEMO_PASSWORD})")


if __name__ == "__main__":
    asyncio.run(seed())
