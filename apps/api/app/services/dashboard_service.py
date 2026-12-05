"""Read model behind the three role dashboards.

Every query is scoped by relationship: a parent reads only the children linked
to their account, a student only their own enrolment and a teacher only the
classes they are assigned to.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.time import local_today, weekday_index
from app.models.school import (
    AcademicYear,
    AcademicYearStatus,
    Announcement,
    Assignment,
    AttendanceRecord,
    AttendanceState,
    Enrolment,
    Grade,
    Lesson,
    ParentLink,
    SchoolClass,
    Subject,
    Submission,
    SubmissionStatus,
    TeachingAssignment,
)
from app.models.user import Role, User
from app.schemas.dashboard import (
    AnnouncementItem,
    AssignmentItem,
    AttentionItem,
    GradeItem,
    GradingItem,
    LessonItem,
    ParentStats,
    ParentSummary,
    PersonRef,
    StudentStats,
    StudentSummary,
    SubjectProgress,
    TeacherStats,
    TeacherSummary,
)

ATTENDANCE_WINDOW_DAYS = 30
ATTENTION_LIMIT = 5


def _utc(value: datetime) -> datetime:
    """SQLite stores instants without an offset; always answer with UTC."""
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def _float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


def _grade_status(percent: float) -> str:
    if percent >= 85:
        return "excellent"
    if percent >= 70:
        return "good"
    return "needs_review"


def _percent_of(score: Any, max_score: Any) -> float:
    maximum = _float(max_score) or 20.0
    return round((_float(score) or 0.0) * 100.0 / maximum, 1)


async def _announcements(session: AsyncSession, role: Role | None) -> list[AnnouncementItem]:
    audience = ["all"] if role is None else ["all", role.value]
    rows = (
        await session.scalars(
            select(Announcement)
            .where(
                Announcement.audience.in_(audience),
                Announcement.published_at.is_not(None),
            )
            .order_by(Announcement.published_at.desc())
            .limit(3)
        )
    ).all()
    items: list[AnnouncementItem] = []
    for item in rows:
        # The query filters drafts, so a published instant is always present.
        assert item.published_at is not None
        items.append(
            AnnouncementItem(
                title=item.title, body=item.body, published_at=_utc(item.published_at)
            )
        )
    return items


async def _attendance_rate(
    session: AsyncSession, student_ids: list[Any], since: date
) -> float | None:
    if not student_ids:
        return None
    total = await session.scalar(
        select(func.count())
        .select_from(AttendanceRecord)
        .where(
            AttendanceRecord.student_id.in_(student_ids),
            AttendanceRecord.on_date >= since,
        )
    )
    present = await session.scalar(
        select(func.count())
        .select_from(AttendanceRecord)
        .where(
            AttendanceRecord.student_id.in_(student_ids),
            AttendanceRecord.on_date >= since,
            AttendanceRecord.status != AttendanceState.absent,
        )
    )
    if not total:
        return None
    return round(100.0 * (present or 0) / total, 1)


async def _student_average(session: AsyncSession, student_id: Any) -> float | None:
    percent = await session.scalar(
        select(func.avg(Grade.score * 100.0 / Grade.max_score)).where(
            Grade.student_id == student_id,
            Grade.published_at.is_not(None),
        )
    )
    value = _float(percent)
    if value is None:
        return None
    return round(value / 5.0, 2)  # grades are shown out of 20


async def _student_grades(session: AsyncSession, student_id: Any) -> list[GradeItem]:
    rows = (
        await session.execute(
            select(Grade, Subject.name)
            .join(Subject, Subject.id == Grade.subject_id)
            .where(
                Grade.student_id == student_id,
                Grade.published_at.is_not(None),
            )
            .order_by(Grade.recorded_at.desc())
            .limit(6)
        )
    ).all()
    items: list[GradeItem] = []
    for grade, subject_name in rows:
        percent = _percent_of(grade.score, grade.max_score)
        items.append(
            GradeItem(
                subject=subject_name,
                score=_float(grade.score) or 0.0,
                max_score=_float(grade.max_score) or 20.0,
                percent=percent,
                status=_grade_status(percent),  # type: ignore[arg-type]
                recorded_at=_utc(grade.recorded_at),
            )
        )
    return items


async def _student_assignments(
    session: AsyncSession, enrolment: Enrolment
) -> list[AssignmentItem]:
    rows = (
        await session.execute(
            select(Assignment, Subject.name, Submission)
            .join(TeachingAssignment, TeachingAssignment.id == Assignment.course_id)
            .join(Subject, Subject.id == TeachingAssignment.subject_id)
            .outerjoin(
                Submission,
                and_(
                    Submission.assignment_id == Assignment.id,
                    Submission.student_id == enrolment.id,
                ),
            )
            .where(
                TeachingAssignment.class_id == enrolment.class_id,
                Assignment.published_at.is_not(None),
            )
            .order_by(Assignment.due_at)
        )
    ).all()
    items: list[AssignmentItem] = []
    for assignment, subject_name, submission in rows:
        status = submission.status.value if submission is not None else "pending"
        items.append(
            AssignmentItem(
                title=assignment.title,
                subject=subject_name,
                due_at=_utc(assignment.due_at),
                status=status,  # type: ignore[arg-type]
                progress=submission.progress if submission is not None else 0,
            )
        )
    items.sort(key=lambda item: (item.due_at, item.title))
    return items


async def _schedule(
    session: AsyncSession, class_id: Any, day: date
) -> list[LessonItem]:
    rows = (
        await session.execute(
            select(Lesson, Subject.name, SchoolClass.name, User.full_name)
            .join(TeachingAssignment, TeachingAssignment.id == Lesson.course_id)
            .join(Subject, Subject.id == TeachingAssignment.subject_id)
            .join(SchoolClass, SchoolClass.id == TeachingAssignment.class_id)
            .join(User, User.id == TeachingAssignment.teacher_user_id)
            .where(
                TeachingAssignment.class_id == class_id,
                Lesson.weekday == weekday_index(day),
            )
            .order_by(Lesson.starts_at)
        )
    ).all()
    return [
        LessonItem(
            starts_at=lesson.starts_at,
            subject=subject_name,
            teacher=teacher_name,
            class_name=class_name,
            room=lesson.room,
        )
        for lesson, subject_name, class_name, teacher_name in rows
    ]


async def _parent_summary(session: AsyncSession, user: User) -> ParentSummary:
    row = (
        await session.execute(
            select(Enrolment, User.full_name, SchoolClass)
            .join(User, User.id == Enrolment.student_user_id)
            .join(SchoolClass, SchoolClass.id == Enrolment.class_id)
            .join(AcademicYear, AcademicYear.id == Enrolment.academic_year_id)
            .join(ParentLink, ParentLink.student_user_id == Enrolment.student_user_id)
            .where(
                ParentLink.parent_user_id == user.id,
                AcademicYear.status == AcademicYearStatus.active,
            )
            .order_by(Enrolment.student_no)
            .limit(1)
        )
    ).first()
    announcements = await _announcements(session, user.role)
    if row is None:
        return ParentSummary(
            child=None,
            stats=ParentStats(
                average=None,
                attendance_rate=None,
                missing_assignments=0,
                upcoming_assignments=0,
            ),
            grades=[],
            upcoming=[],
            announcements=announcements,
        )

    enrolment, child_name, class_group = row
    assignments = await _student_assignments(session, enrolment)
    now = datetime.now(UTC)
    upcoming = [item for item in assignments if item.due_at >= now]
    missing = sum(
        1
        for item in assignments
        if item.due_at < now and item.status not in {"submitted", "late"}
    )
    since = local_today() - timedelta(days=ATTENDANCE_WINDOW_DAYS)
    return ParentSummary(
        child=PersonRef(
            full_name=child_name,
            class_name=class_group.name,
            grade_level=class_group.grade_level,
        ),
        stats=ParentStats(
            average=await _student_average(session, enrolment.id),
            attendance_rate=await _attendance_rate(session, [enrolment.id], since),
            missing_assignments=missing,
            upcoming_assignments=len(upcoming),
        ),
        grades=await _student_grades(session, enrolment.id),
        upcoming=upcoming[:4],
        announcements=announcements,
    )


async def _student_summary(session: AsyncSession, user: User) -> StudentSummary:
    row = (
        await session.execute(
            select(Enrolment, User.full_name, SchoolClass)
            .join(User, User.id == Enrolment.student_user_id)
            .join(SchoolClass, SchoolClass.id == Enrolment.class_id)
            .join(AcademicYear, AcademicYear.id == Enrolment.academic_year_id)
            .where(
                Enrolment.student_user_id == user.id,
                AcademicYear.status == AcademicYearStatus.active,
            )
            .limit(1)
        )
    ).first()
    announcements = await _announcements(session, user.role)
    if row is None:
        return StudentSummary(
            student=None,
            stats=StudentStats(
                average=None,
                pending_assignments=0,
                attendance_rate=None,
                announcements=len(announcements),
            ),
            schedule=[],
            assignments=[],
            progress=[],
            announcements=announcements,
        )

    enrolment, student_name, class_group = row
    today = local_today()
    assignments = await _student_assignments(session, enrolment)
    open_statuses = {"pending", "not_started", "in_progress"}
    pending = sum(1 for item in assignments if item.status in open_statuses)
    since = today - timedelta(days=ATTENDANCE_WINDOW_DAYS)

    progress_rows = (
        await session.execute(
            select(
                Subject.name,
                func.avg(Grade.score * 100.0 / Grade.max_score),
            )
            .join(Grade, Grade.subject_id == Subject.id)
            .where(
                Grade.student_id == enrolment.id,
                Grade.published_at.is_not(None),
            )
            .group_by(Subject.id, Subject.name)
            .order_by(Subject.name)
        )
    ).all()
    progress = [
        SubjectProgress(subject=name, percent=round(_float(value) or 0.0))
        for name, value in progress_rows
    ]

    return StudentSummary(
        student=PersonRef(
            full_name=student_name,
            class_name=class_group.name,
            grade_level=class_group.grade_level,
        ),
        stats=StudentStats(
            average=await _student_average(session, enrolment.id),
            pending_assignments=pending,
            attendance_rate=await _attendance_rate(session, [enrolment.id], since),
            announcements=len(announcements),
        ),
        schedule=await _schedule(session, enrolment.class_id, today),
        assignments=assignments[:5],
        progress=progress,
        announcements=announcements,
    )


async def _teacher_summary(session: AsyncSession, user: User) -> TeacherSummary:
    today = local_today()
    course_rows = (
        await session.execute(
            select(TeachingAssignment, Subject.name, SchoolClass.name, SchoolClass.id)
            .join(Subject, Subject.id == TeachingAssignment.subject_id)
            .join(SchoolClass, SchoolClass.id == TeachingAssignment.class_id)
            .where(TeachingAssignment.teacher_user_id == user.id)
            .order_by(SchoolClass.name, Subject.name)
        )
    ).all()
    course_ids = [course.id for course, *_rest in course_rows]
    class_ids = sorted({course.class_id for course, *_rest in course_rows})
    class_by_course = {course.id: course.class_id for course, *_rest in course_rows}

    today_classes: list[LessonItem] = []
    if course_ids:
        lesson_rows = (
            await session.execute(
                select(Lesson, Subject.name, SchoolClass.name)
                .join(TeachingAssignment, TeachingAssignment.id == Lesson.course_id)
                .join(Subject, Subject.id == TeachingAssignment.subject_id)
                .join(SchoolClass, SchoolClass.id == TeachingAssignment.class_id)
                .where(Lesson.course_id.in_(course_ids), Lesson.weekday == weekday_index(today))
                .order_by(Lesson.starts_at)
            )
        ).all()
        for lesson, subject_name, class_name in lesson_rows:
            class_id = class_by_course.get(lesson.course_id)
            present = await session.scalar(
                select(func.count())
                .select_from(AttendanceRecord)
                .join(Enrolment, Enrolment.id == AttendanceRecord.student_id)
                .where(
                    AttendanceRecord.on_date == today,
                    AttendanceRecord.status != AttendanceState.absent,
                    Enrolment.class_id == class_id,
                )
            )
            total = await session.scalar(
                select(func.count())
                .select_from(Enrolment)
                .where(Enrolment.class_id == class_id)
            )
            today_classes.append(
                LessonItem(
                    starts_at=lesson.starts_at,
                    subject=subject_name,
                    teacher=user.full_name,
                    class_name=class_name,
                    room=lesson.room,
                    present=present or 0,
                    total=total or 0,
                )
            )

    student_ids: list[Any] = []
    student_names: dict[Any, str] = {}
    student_by_id: dict[Any, Enrolment] = {}
    if class_ids:
        student_rows = (
            await session.execute(
                select(Enrolment, User.full_name)
                .join(User, User.id == Enrolment.student_user_id)
                .where(Enrolment.class_id.in_(class_ids))
            )
        ).all()
        for student, full_name in student_rows:
            student_ids.append(student.id)
            student_names[student.id] = full_name
            student_by_id[student.id] = student

    grading_rows: list[GradingItem] = []
    if course_ids:
        rows = (
            await session.execute(
                select(
                    Assignment,
                    SchoolClass.name,
                    func.count(Submission.id),
                )
                .join(TeachingAssignment, TeachingAssignment.id == Assignment.course_id)
                .join(SchoolClass, SchoolClass.id == TeachingAssignment.class_id)
                .outerjoin(
                    Submission,
                    and_(
                        Submission.assignment_id == Assignment.id,
                        Submission.status == SubmissionStatus.submitted,
                    ),
                )
                .where(
                    TeachingAssignment.id.in_(course_ids),
                    Assignment.due_at < datetime.now(UTC),
                )
                .group_by(Assignment.id, SchoolClass.name)
                .order_by(Assignment.due_at.desc())
                .limit(4)
            )
        ).all()
        grading_rows = [
            GradingItem(
                title=assignment.title,
                class_name=class_name,
                count=count,
                due_at=_utc(assignment.due_at),
            )
            for assignment, class_name, count in rows
        ]

    attention = await _attention(session, student_ids, student_names, student_by_id)
    since = today - timedelta(days=ATTENDANCE_WINDOW_DAYS)
    return TeacherSummary(
        stats=TeacherStats(
            classes_today=len(today_classes),
            students=len(student_ids),
            to_grade=sum(item.count for item in grading_rows),
            attendance_rate=await _attendance_rate(session, student_ids, since),
        ),
        today_classes=today_classes,
        to_grade=grading_rows,
        attention=attention,
    )


async def _attention(
    session: AsyncSession,
    student_ids: list[Any],
    student_names: dict[Any, str],
    student_by_id: dict[Any, Enrolment],
) -> list[AttentionItem]:
    if not student_ids:
        return []
    grades = {
        row[0]: _float(row[1])
        for row in (
            await session.execute(
                select(
                    Grade.student_id,
                    func.avg(Grade.score * 100.0 / Grade.max_score),
                )
                .where(Grade.student_id.in_(student_ids))
                .group_by(Grade.student_id)
            )
        ).all()
    }
    absences = {
        row[0]: row[1]
        for row in (
            await session.execute(
                select(AttendanceRecord.student_id, func.count())
                .where(
                    AttendanceRecord.student_id.in_(student_ids),
                    AttendanceRecord.status == AttendanceState.absent,
                )
                .group_by(AttendanceRecord.student_id)
            )
        ).all()
    }
    missing = {
        row[0]: row[1]
        for row in (
            await session.execute(
                select(Submission.student_id, func.count())
                .where(
                    Submission.student_id.in_(student_ids),
                    Submission.status.in_(
                        [SubmissionStatus.not_started, SubmissionStatus.in_progress]
                    ),
                )
                .group_by(Submission.student_id)
            )
        ).all()
    }

    items: list[AttentionItem] = []
    for student_id in student_ids:
        percent = grades.get(student_id)
        absence_count = absences.get(student_id, 0)
        missing_count = missing.get(student_id, 0)
        item: AttentionItem | None = None
        if percent is not None and percent / 5.0 < 15:
            item = AttentionItem(
                name=student_names[student_id],
                kind="grades",
                value=round(percent / 5.0, 1),
                count=0,
            )
        elif absence_count >= 2:
            item = AttentionItem(
                name=student_names[student_id],
                kind="attendance",
                value=None,
                count=absence_count,
            )
        elif missing_count >= 2:
            item = AttentionItem(
                name=student_names[student_id],
                kind="assignments",
                value=None,
                count=missing_count,
            )
        if item is not None:
            items.append(item)
        if len(items) >= ATTENTION_LIMIT:
            break
    return items


async def build_summary(
    session: AsyncSession, user: User
) -> ParentSummary | StudentSummary | TeacherSummary:
    if user.role is Role.parent:
        return await _parent_summary(session, user)
    if user.role is Role.teacher:
        return await _teacher_summary(session, user)
    return await _student_summary(session, user)
