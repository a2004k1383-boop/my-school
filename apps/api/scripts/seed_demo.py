"""Seed demo users and school data for local development."""

from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import SessionLocal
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

DEMO_PASSWORD = "Demo1234"
TERM = "1404-1"
CLASS_NAME = "نهم — الف"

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

# subject, teacher email, room
COURSES: list[tuple[str, str, str]] = [
    ("ریاضی", "teacher@demo.example.com", "کلاس ۲۰۱"),
    ("علوم تجربی", "teacher@demo.example.com", "آزمایشگاه"),
    ("ادبیات فارسی", "teacher3@demo.example.com", "کلاس ۲۰۳"),
    ("مطالعات اجتماعی", "teacher2@demo.example.com", "کلاس ۲۰۵"),
    ("زبان انگلیسی", "teacher3@demo.example.com", "کلاس ۲۰۷"),
]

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


async def seed_school(session, users: dict[str, User]) -> None:
    if await session.scalar(select(ClassGroup).where(ClassGroup.name == CLASS_NAME)):
        return

    class_group = ClassGroup(name=CLASS_NAME, grade_level=9, room="کلاس ۲۰۱")
    session.add(class_group)

    subjects = {name: Subject(name=name) for name in SUBJECTS}
    session.add_all(subjects.values())
    await session.flush()

    courses: dict[str, Course] = {}
    for subject_name, teacher_email, room in COURSES:
        course = Course(
            class_id=class_group.id,
            subject_id=subjects[subject_name].id,
            teacher_id=users[teacher_email].id,
            room=room,
        )
        session.add(course)
        courses[subject_name] = course
    await session.flush()

    for subject_index, subject_name in enumerate(SUBJECTS):
        for weekday in range(7):
            session.add(
                Lesson(
                    course_id=courses[subject_name].id,
                    weekday=weekday,
                    starts_at=LESSON_TIMES[subject_index],
                    room=courses[subject_name].room,
                )
            )

    students: dict[str, Student] = {}
    for email, _full_name, student_no, guardian_email, scores in STUDENTS:
        student = Student(
            user_id=users[email].id,
            class_id=class_group.id,
            guardian_user_id=(
                users[guardian_email].id if guardian_email is not None else None
            ),
            student_no=student_no,
        )
        session.add(student)
        await session.flush()
        students[student_no] = student

        for offset, score in enumerate(scores):
            session.add(
                Grade(
                    student_id=student.id,
                    subject_id=subjects[SUBJECTS[offset]].id,
                    score=score,
                    max_score=20,
                    term=TERM,
                    recorded_at=datetime.now(UTC) - timedelta(days=offset * 3 + 2),
                )
            )

    assignments: dict[str, Assignment] = {}
    now = datetime.now(UTC)
    for subject_name, title, offset in ASSIGNMENTS:
        assignment = Assignment(
            course_id=courses[subject_name].id,
            title=title,
            due_at=now + timedelta(days=offset),
            published_at=now - timedelta(days=5),
        )
        session.add(assignment)
        assignments[title] = assignment
    await session.flush()

    for student_no, student in students.items():
        for title, assignment in assignments.items():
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
                    student_id=student.id,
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
        for student_no, student in students.items():
            limit = ABSENCES.get(student_no, 1)
            status = (
                AttendanceState.absent
                if day_offset in ABSENCE_DAYS[:limit]
                else AttendanceState.present
            )
            session.add(
                AttendanceRecord(student_id=student.id, on_date=day, status=status)
            )

    for index, (title, body) in enumerate(ANNOUNCEMENTS):
        session.add(
            Announcement(
                title=title,
                body=body,
                audience="all",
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
