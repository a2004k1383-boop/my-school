"""Teacher-authored content: assignments, announcements, and grades.

Every write is authorized from the stored ``courses`` rows: a teacher may act
only on a course where ``courses.teacher_id`` is their own id. The class is
never taken from the request as proof of scope, and an unknown id and an
out-of-scope id produce the same ``404`` (see ``docs/SRS.md`` §3.2).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.time import end_of_local_day, utc_now
from app.models.audit_log import AuditLog
from app.models.school import (
    Announcement,
    Assignment,
    Enrolment,
    Grade,
    TeachingAssignment,
)
from app.models.user import Role, User
from app.schemas.teaching import AnnouncementCreate, AssignmentCreate, GradeCreate


def _forbidden() -> AppError:
    return AppError(
        "forbidden", 403, "Forbidden", "این عملیات فقط برای معلم همان درس مجاز است."
    )


def _course_not_found() -> AppError:
    return AppError("course_not_found", 404, "Not found", "کلاس یا درس یافت نشد.")


def _class_not_found() -> AppError:
    return AppError("class_not_found", 404, "Not found", "کلاس یافت نشد.")


def _student_not_found() -> AppError:
    return AppError("student_not_found", 404, "Not found", "دانش‌آموز یافت نشد.")


def _assignment_not_found() -> AppError:
    return AppError("assignment_not_found", 404, "Not found", "تکلیف یافت نشد.")


def _announcement_not_found() -> AppError:
    return AppError("announcement_not_found", 404, "Not found", "اطلاعیه یافت نشد.")


def _audit(
    actor: User,
    action: str,
    target_type: str,
    target_id: Any,
    extra: dict[str, Any] | None = None,
) -> AuditLog:
    return AuditLog(
        actor_id=actor.id,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        extra=extra or {},
    )


async def _taught_course(
    session: AsyncSession, user: User, course_id: uuid.UUID
) -> TeachingAssignment:
    if user.role is not Role.teacher:
        raise _forbidden()
    course = await session.scalar(
        select(TeachingAssignment).where(
            TeachingAssignment.id == course_id,
            TeachingAssignment.teacher_user_id == user.id,
        )
    )
    if course is None:
        raise _course_not_found()
    return course


async def _taught_class(
    session: AsyncSession, user: User, class_id: uuid.UUID
) -> uuid.UUID:
    if user.role is not Role.teacher:
        raise _forbidden()
    taught = await session.scalar(
        select(TeachingAssignment.id)
        .where(
            TeachingAssignment.class_id == class_id,
            TeachingAssignment.teacher_user_id == user.id,
        )
        .limit(1)
    )
    if taught is None:
        raise _class_not_found()
    return class_id


async def create_assignment(
    session: AsyncSession, user: User, payload: AssignmentCreate
) -> Assignment:
    course = await _taught_course(session, user, payload.course_id)
    due_at = end_of_local_day(payload.due_on)
    if due_at <= utc_now():
        raise AppError(
            "due_date_in_past",
            422,
            "Invalid due date",
            "مهلت تحویل تکلیف نمی‌تواند در گذشته باشد.",
        )

    published_at = utc_now() if payload.publish else None
    assignment = Assignment(
        course_id=course.id,
        title=payload.title,
        description=payload.description,
        due_at=due_at,
        published_at=published_at,
    )
    session.add(assignment)
    await session.flush()
    session.add(
        _audit(
            user,
            "assignment.created",
            "assignment",
            assignment.id,
            {"course_id": str(course.id), "published": published_at is not None},
        )
    )
    await session.commit()
    await session.refresh(assignment)
    return assignment


async def publish_assignment(
    session: AsyncSession, user: User, assignment_id: uuid.UUID
) -> Assignment:
    if user.role is not Role.teacher:
        raise _forbidden()
    assignment = await session.scalar(
        select(Assignment)
        .join(TeachingAssignment, TeachingAssignment.id == Assignment.course_id)
        .where(
            Assignment.id == assignment_id,
            TeachingAssignment.teacher_user_id == user.id,
        )
    )
    if assignment is None:
        raise _assignment_not_found()

    if assignment.published_at is None:
        assignment.published_at = utc_now()
        session.add(
            _audit(user, "assignment.published", "assignment", assignment.id, {"published": True})
        )
        await session.commit()
        await session.refresh(assignment)
    return assignment


async def create_announcement(
    session: AsyncSession, user: User, payload: AnnouncementCreate
) -> Announcement:
    await _taught_class(session, user, payload.class_id)
    published_at = utc_now() if payload.publish else None
    announcement = Announcement(
        title=payload.title,
        body=payload.body,
        audience="class",
        class_id=payload.class_id,
        author_id=user.id,
        published_at=published_at,
    )
    session.add(announcement)
    await session.flush()
    session.add(
        _audit(
            user,
            "announcement.published" if published_at else "announcement.drafted",
            "announcement",
            announcement.id,
            {"class_id": str(payload.class_id)},
        )
    )
    await session.commit()
    await session.refresh(announcement)
    return announcement


async def publish_announcement(
    session: AsyncSession, user: User, announcement_id: uuid.UUID
) -> Announcement:
    if user.role is not Role.teacher:
        raise _forbidden()
    announcement = await session.scalar(
        select(Announcement)
        .join(TeachingAssignment, TeachingAssignment.class_id == Announcement.class_id)
        .where(
            Announcement.id == announcement_id,
            TeachingAssignment.teacher_user_id == user.id,
        )
    )
    if announcement is None:
        raise _announcement_not_found()

    if announcement.published_at is None:
        announcement.published_at = utc_now()
        session.add(
            _audit(
                user,
                "announcement.published",
                "announcement",
                announcement.id,
                {"class_id": str(announcement.class_id)},
            )
        )
        await session.commit()
        await session.refresh(announcement)
    return announcement


async def record_grade(session: AsyncSession, user: User, payload: GradeCreate) -> Grade:
    course = await _taught_course(session, user, payload.course_id)
    enrolment = await session.get(Enrolment, payload.student_id)
    if enrolment is None or enrolment.class_id != course.class_id:
        raise _student_not_found()

    # One row per (student, subject, assessment title): a second recording of the
    # same assessment updates it, and the audit entry keeps the previous value.
    grade = await session.scalar(
        select(Grade)
        .where(
            Grade.student_id == enrolment.id,
            Grade.subject_id == course.subject_id,
            Grade.title == payload.title,
        )
        .order_by(Grade.recorded_at.desc())
        .limit(1)
    )
    previous: float | None = None
    recorded_at = utc_now()
    published_at = utc_now() if payload.publish else None

    if grade is None:
        grade = Grade(
            student_id=enrolment.id,
            subject_id=course.subject_id,
            title=payload.title,
            term=payload.term,
        )
        session.add(grade)
    else:
        previous = float(grade.score)
        grade.term = payload.term
        if payload.publish:
            grade.published_at = published_at

    grade.score = payload.value
    grade.max_score = payload.scale
    grade.weight = payload.weight
    grade.assessment_on = payload.assessed_on
    grade.recorded_by = user.id
    grade.recorded_at = recorded_at

    await session.flush()
    session.add(
        _audit(
            user,
            "grade.recorded",
            "grade",
            grade.id,
            {
                "student_id": str(enrolment.id),
                "subject_id": str(course.subject_id),
                "title": payload.title,
                "previous": previous,
                "value": payload.value,
                "scale": payload.scale,
                "weight": payload.weight,
                "published": grade.published_at is not None,
            },
        )
    )
    await session.commit()
    await session.refresh(grade)
    return grade
