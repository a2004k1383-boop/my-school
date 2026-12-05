"""Relationship scope resolution and scoped reads (F-003).

The scope is derived from stored relationships on every request and is never
taken from the client. Reads filter with the resulting ids inside the SQL
statement, so an out-of-scope identifier and an unknown one take the same query
path and return the same ``404`` body (SPEC §9, FR-PPL-007).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import NoReturn

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models.audit_log import AuditLog
from app.models.school import (
    AcademicYear,
    AcademicYearStatus,
    Enrolment,
    ParentLink,
    Period,
    SchoolClass,
    Subject,
    TeachingAssignment,
)
from app.models.user import Role, User
from app.schemas.people import (
    AcademicYearSummary,
    ChildSummary,
    ClassSummary,
    PeriodSummary,
    RosterEntry,
    ScopeSummary,
    StructureResponse,
    StudentDetail,
    SubjectSummary,
    SubjectWithTeacher,
    TaughtClass,
)


@dataclass(frozen=True)
class Scope:
    """The caller's stored relationships for the active academic year."""

    kind: Role
    academic_year_id: uuid.UUID | None
    child_user_ids: tuple[uuid.UUID, ...] = ()
    class_ids: tuple[uuid.UUID, ...] = ()
    homeroom_class_ids: tuple[uuid.UUID, ...] = ()
    student_user_id: uuid.UUID | None = None
    enrolment_id: uuid.UUID | None = None


def _forbidden(detail: str) -> AppError:
    return AppError("forbidden", 403, "Forbidden", detail)


def _class_not_found() -> AppError:
    return AppError("class_not_found", 404, "Not found", "کلاس یافت نشد.")


def _student_not_found() -> AppError:
    return AppError("student_not_found", 404, "Not found", "دانش‌آموز یافت نشد.")


async def _deny(
    session: AsyncSession, user: User, endpoint: str, error: AppError
) -> NoReturn:
    """Record a denial without payload and raise it (FR-PPL-014).

    The audit row is committed before the error is raised: the request session
    is otherwise closed without flushing on the exception path.
    """
    session.add(
        AuditLog(
            actor_id=user.id,
            action="security.denied",
            target_type="endpoint",
            target_id=endpoint,
            extra={"outcome": error.code, "role": user.role.value},
        )
    )
    await session.commit()
    raise error


async def active_year(session: AsyncSession) -> AcademicYear | None:
    return await session.scalar(
        select(AcademicYear).where(AcademicYear.status == AcademicYearStatus.active)
    )


async def resolve_scope(session: AsyncSession, user: User) -> Scope:
    """Build the caller's scope with three indexed selects and no N+1."""
    year = await active_year(session)
    year_id = year.id if year is not None else None

    if user.role is Role.parent:
        child_ids = tuple(
            (
                await session.scalars(
                    select(ParentLink.student_user_id)
                    .where(ParentLink.parent_user_id == user.id)
                    .order_by(ParentLink.student_user_id)
                )
            ).all()
        )
        return Scope(kind=Role.parent, academic_year_id=year_id, child_user_ids=child_ids)

    if user.role is Role.student:
        enrolment = await session.scalar(
            select(Enrolment).where(
                Enrolment.student_user_id == user.id,
                Enrolment.academic_year_id == year_id,
            )
        )
        return Scope(
            kind=Role.student,
            academic_year_id=year_id,
            student_user_id=user.id,
            enrolment_id=enrolment.id if enrolment is not None else None,
            class_ids=(enrolment.class_id,) if enrolment is not None else (),
        )

    assigned = tuple(
        (
            await session.scalars(
                select(TeachingAssignment.class_id)
                .join(SchoolClass, SchoolClass.id == TeachingAssignment.class_id)
                .where(
                    TeachingAssignment.teacher_user_id == user.id,
                    SchoolClass.academic_year_id == year_id,
                )
                .distinct()
            )
        ).all()
    )
    homeroom = tuple(
        (
            await session.scalars(
                select(SchoolClass.id).where(
                    SchoolClass.homeroom_teacher_id == user.id,
                    SchoolClass.academic_year_id == year_id,
                )
            )
        ).all()
    )
    return Scope(
        kind=Role.teacher,
        academic_year_id=year_id,
        class_ids=tuple(sorted(set(assigned) | set(homeroom))),
        homeroom_class_ids=homeroom,
    )


def _class_summary(row: SchoolClass) -> ClassSummary:
    return ClassSummary(
        id=row.id, name=row.name, grade_level=row.grade_level, room=row.room
    )


async def _class_rows(
    session: AsyncSession, class_ids: tuple[uuid.UUID, ...]
) -> dict[uuid.UUID, SchoolClass]:
    if not class_ids:
        return {}
    rows = (
        await session.scalars(select(SchoolClass).where(SchoolClass.id.in_(class_ids)))
    ).all()
    return {row.id: row for row in rows}


async def children(session: AsyncSession, user: User, scope: Scope) -> list[ChildSummary]:
    if user.role is not Role.parent:
        await _deny(
            session,
            user,
            "GET /people/me/children",
            _forbidden("این مسیر فقط برای والدین است."),
        )
    if not scope.child_user_ids:
        return []

    users = {
        row_id: full_name
        for row_id, full_name in (
            await session.execute(
                select(User.id, User.full_name).where(
                    User.id.in_(scope.child_user_ids)
                )
            )
        ).all()
    }
    enrolments: dict[uuid.UUID, tuple[str, uuid.UUID | None]] = {}
    homeroom_names: dict[uuid.UUID, str] = {}
    if scope.academic_year_id is not None:
        rows = (
            await session.execute(
                select(Enrolment.student_user_id, Enrolment.student_no, Enrolment.class_id)
                .where(
                    Enrolment.student_user_id.in_(scope.child_user_ids),
                    Enrolment.academic_year_id == scope.academic_year_id,
                )
            )
        ).all()
        for student_user_id, student_no, enrolled_class_id in rows:
            enrolments[student_user_id] = (student_no, enrolled_class_id)

    classes = await _class_rows(
        session,
        tuple(
            {
                enrolled_class_id
                for _no, enrolled_class_id in enrolments.values()
                if enrolled_class_id is not None
            }
        ),
    )
    if classes:
        homeroom_names = {
            class_id: name
            for class_id, name in (
                await session.execute(
                    select(SchoolClass.id, User.full_name)
                    .join(User, User.id == SchoolClass.homeroom_teacher_id)
                    .where(SchoolClass.id.in_(tuple(classes)))
                )
            ).all()
        }

    items: list[ChildSummary] = []
    for child_id in sorted(users, key=lambda cid: users[cid]):
        student_no, class_id = enrolments.get(child_id, ("", None))
        class_row = classes.get(class_id) if class_id is not None else None
        items.append(
            ChildSummary.model_validate(
                {
                    "student_id": child_id,
                    "full_name": users[child_id],
                    "student_no": student_no,
                    "class": _class_summary(class_row) if class_row else None,
                    "homeroom_teacher_name": (
                        homeroom_names.get(class_row.id) if class_row else None
                    ),
                }
            )
        )
    return items


async def taught_classes(
    session: AsyncSession, user: User, scope: Scope
) -> list[TaughtClass]:
    if user.role is not Role.teacher:
        await _deny(
            session,
            user,
            "GET /people/me/classes",
            _forbidden("این مسیر فقط برای معلمان است."),
        )
    classes = await _class_rows(session, scope.class_ids)
    if not classes:
        return []

    subject_rows = (
        await session.execute(
            select(TeachingAssignment.class_id, Subject.id, Subject.name)
            .join(Subject, Subject.id == TeachingAssignment.subject_id)
            .where(TeachingAssignment.class_id.in_(tuple(classes)))
            .order_by(Subject.name)
        )
    ).all()
    subjects: dict[uuid.UUID, list[SubjectSummary]] = {}
    for class_id, subject_id, name in subject_rows:
        subjects.setdefault(class_id, []).append(
            SubjectSummary(id=subject_id, name=name)
        )

    return [
        TaughtClass(
            id=class_row.id,
            name=class_row.name,
            grade_level=class_row.grade_level,
            room=class_row.room,
            is_homeroom=class_row.id in set(scope.homeroom_class_ids),
            subjects=subjects.get(class_row.id, []),
        )
        for class_row in sorted(classes.values(), key=lambda row: row.name)
    ]


async def class_roster(
    session: AsyncSession, user: User, scope: Scope, class_id: uuid.UUID
) -> list[RosterEntry]:
    # A class outside the caller's scope is indistinguishable from an unknown
    # class: both return 404 class_not_found (FR-PPL-011).
    if class_id not in set(scope.class_ids):
        await _deny(
            session,
            user,
            "GET /people/classes/{class_id}/students",
            _class_not_found(),
        )

    rows = (
        await session.execute(
            select(Enrolment.student_user_id, User.full_name, Enrolment.student_no)
            .join(User, User.id == Enrolment.student_user_id)
            .where(Enrolment.class_id == class_id)
            .order_by(User.full_name, Enrolment.student_no)
        )
    ).all()
    return [
        RosterEntry(student_id=student_id, full_name=full_name, student_no=student_no)
        for student_id, full_name, student_no in rows
    ]


def _may_read_student(user: User, scope: Scope, student_id: uuid.UUID) -> bool:
    if user.role is Role.parent:
        return student_id in set(scope.child_user_ids)
    if user.role is Role.student:
        return student_id == user.id
    return False


async def _enrolment_class_ids(
    session: AsyncSession, scope: Scope, student_ids: tuple[uuid.UUID, ...]
) -> dict[uuid.UUID, tuple[Enrolment, SchoolClass]]:
    if not student_ids or scope.academic_year_id is None:
        return {}
    rows = (
        await session.execute(
            select(Enrolment, SchoolClass)
            .join(SchoolClass, SchoolClass.id == Enrolment.class_id)
            .where(
                Enrolment.student_user_id.in_(student_ids),
                Enrolment.academic_year_id == scope.academic_year_id,
            )
        )
    ).all()
    return {enrolment.student_user_id: (enrolment, class_row) for enrolment, class_row in rows}


async def student_detail(
    session: AsyncSession, user: User, scope: Scope, student_id: uuid.UUID
) -> StudentDetail:
    endpoint = "GET /people/students/{student_id}"
    allowed = _may_read_student(user, scope, student_id)
    if not allowed and user.role is Role.teacher:
        enrolment = await session.scalar(
            select(Enrolment).where(
                Enrolment.student_user_id == student_id,
                Enrolment.academic_year_id == scope.academic_year_id,
            )
        )
        allowed = enrolment is not None and enrolment.class_id in set(scope.class_ids)
    if not allowed:
        await _deny(session, user, endpoint, _student_not_found())

    student = await session.get(User, student_id)
    if student is None:
        await _deny(session, user, endpoint, _student_not_found())

    rows = await _enrolment_class_ids(session, scope, (student_id,))
    enrolment, class_row = rows.get(student_id, (None, None))

    subjects: list[SubjectWithTeacher] = []
    if class_row is not None:
        subject_rows = (
            await session.execute(
                select(Subject.id, Subject.name, User.full_name)
                .join(
                    TeachingAssignment,
                    TeachingAssignment.subject_id == Subject.id,
                )
                .join(User, User.id == TeachingAssignment.teacher_user_id)
                .where(TeachingAssignment.class_id == class_row.id)
                .order_by(Subject.name)
            )
        ).all()
        subjects = [
            SubjectWithTeacher(id=subject_id, name=name, teacher_name=teacher_name)
            for subject_id, name, teacher_name in subject_rows
        ]

    return StudentDetail.model_validate(
        {
            "student_id": student.id,
            "full_name": student.full_name,
            "student_no": enrolment.student_no if enrolment is not None else "",
            "class": _class_summary(class_row) if class_row is not None else None,
            "subjects": subjects,
        }
    )


async def structure(session: AsyncSession, user: User, scope: Scope) -> StructureResponse:
    year = await active_year(session)
    periods = (
        (
            await session.scalars(
                select(Period)
                .where(Period.academic_year_id == scope.academic_year_id)
                .order_by(Period.number)
            )
        ).all()
        if scope.academic_year_id is not None
        else []
    )

    if user.role is Role.parent:
        scope_summary = ScopeSummary(
            kind="parent", children=await children(session, user, scope)
        )
    elif user.role is Role.teacher:
        scope_summary = ScopeSummary(
            kind="teacher", classes=await taught_classes(session, user, scope)
        )
    else:
        detail = (
            await student_detail(session, user, scope, user.id)
            if scope.enrolment_id is not None
            else None
        )
        scope_summary = ScopeSummary(kind="student", student=detail)

    return StructureResponse(
        academic_year=(
            AcademicYearSummary.model_validate(year) if year is not None else None
        ),
        periods=[PeriodSummary.model_validate(period) for period in periods],
        scope=scope_summary,
    )
