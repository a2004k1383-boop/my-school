"""Write-path tests for assignments, announcements, and grades.

Each test seeds the minimum school structure directly in the database and drives
the API with a bearer token, so authorization is exercised through the real
dependency chain rather than by calling services in isolation.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.security import create_access_token
from app.core.time import end_of_local_day, utc_now
from app.models.audit_log import AuditLog
from app.models.school import (
    AcademicYear,
    AcademicYearStatus,
    Enrolment,
    Grade,
    ParentLink,
    SchoolClass,
    Subject,
    TeachingAssignment,
)
from app.models.user import Role, User

Structure = dict[str, Any]


async def _seed(session_factory: async_sessionmaker[AsyncSession]) -> Structure:
    async with session_factory() as session:
        teacher = User(
            email="teacher@test.example",
            password_hash="x",
            full_name="معلم ریاضی",
            role=Role.teacher,
        )
        other_teacher = User(
            email="other@test.example",
            password_hash="x",
            full_name="معلم دیگر",
            role=Role.teacher,
        )
        parent = User(
            email="parent@test.example",
            password_hash="x",
            full_name="والد",
            role=Role.parent,
        )
        student_user = User(
            email="student@test.example",
            password_hash="x",
            full_name="علی احمدی",
            role=Role.student,
        )
        year = AcademicYear(
            title="۱۴۰۴–۱۴۰۵",
            starts_on=date(2025, 9, 23),
            ends_on=date(2026, 6, 20),
            status=AcademicYearStatus.active,
        )
        session.add(year)
        await session.flush()
        class_a = SchoolClass(
            academic_year_id=year.id, name="نهم — الف", grade_level=9, room="۱۰۱"
        )
        class_b = SchoolClass(
            academic_year_id=year.id, name="نهم — ب", grade_level=9, room="۱۰۲"
        )
        subject = Subject(name="ریاضی")
        session.add_all(
            [teacher, other_teacher, parent, student_user, class_a, class_b, subject]
        )
        await session.flush()

        course_a = TeachingAssignment(
            class_id=class_a.id, subject_id=subject.id, teacher_user_id=teacher.id
        )
        course_b = TeachingAssignment(
            class_id=class_b.id, subject_id=subject.id, teacher_user_id=other_teacher.id
        )
        enrolment = Enrolment(
            student_user_id=student_user.id,
            class_id=class_a.id,
            academic_year_id=year.id,
            student_no="99001",
        )
        session.add_all(
            [
                course_a,
                course_b,
                enrolment,
                ParentLink(
                    parent_user_id=parent.id,
                    student_user_id=student_user.id,
                    relationship="guardian",
                ),
            ]
        )
        await session.commit()

        return {
            "teacher_id": teacher.id,
            "other_teacher_id": other_teacher.id,
            "parent_id": parent.id,
            "student_user_id": student_user.id,
            "student_id": enrolment.id,
            "year_id": year.id,
            "class_a": class_a.id,
            "class_b": class_b.id,
            "course_a": course_a.id,
            "course_b": course_b.id,
        }


def _auth(user_id: uuid.UUID, role: str) -> dict[str, str]:
    token, _ = create_access_token(user_id, role)
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_teacher_creates_published_assignment_with_end_of_day_due(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    due_on = date.today() + timedelta(days=3)

    response = await client.post(
        "/api/v1/assignments",
        json={
            "course_id": str(data["course_a"]),
            "title": "حل تمرین‌های فصل ۲",
            "description": "تمرین ۱ تا ۱۰",
            "due_on": due_on.isoformat(),
            "publish": True,
        },
        headers=_auth(data["teacher_id"], "teacher"),
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["title"] == "حل تمرین‌های فصل ۲"
    assert body["published_at"] is not None
    expected_due = end_of_local_day(due_on).replace(tzinfo=None)
    assert datetime.fromisoformat(body["due_at"].replace("Z", "+00:00")).replace(
        tzinfo=None
    ) == expected_due


@pytest.mark.asyncio
async def test_non_teacher_cannot_write(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    response = await client.post(
        "/api/v1/assignments",
        json={
            "course_id": str(data["course_a"]),
            "title": "تکلیف",
            "due_on": (date.today() + timedelta(days=1)).isoformat(),
            "publish": True,
        },
        headers=_auth(data["parent_id"], "parent"),
    )
    assert response.status_code == 403
    assert response.json()["code"] == "forbidden"


@pytest.mark.asyncio
async def test_assignment_for_another_teachers_course_is_not_found(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    response = await client.post(
        "/api/v1/assignments",
        json={
            "course_id": str(data["course_b"]),
            "title": "تکلیف",
            "due_on": (date.today() + timedelta(days=1)).isoformat(),
            "publish": True,
        },
        headers=_auth(data["teacher_id"], "teacher"),
    )
    assert response.status_code == 404
    assert response.json()["code"] == "course_not_found"


@pytest.mark.asyncio
async def test_due_date_in_the_past_is_rejected(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    response = await client.post(
        "/api/v1/assignments",
        json={
            "course_id": str(data["course_a"]),
            "title": "تکلیف قدیمی",
            "due_on": (date.today() - timedelta(days=1)).isoformat(),
            "publish": True,
        },
        headers=_auth(data["teacher_id"], "teacher"),
    )
    assert response.status_code == 422
    assert response.json()["code"] == "due_date_in_past"


@pytest.mark.asyncio
async def test_draft_assignment_can_be_published_once_idempotently(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    headers = _auth(data["teacher_id"], "teacher")
    created = await client.post(
        "/api/v1/assignments",
        json={
            "course_id": str(data["course_a"]),
            "title": "پیش‌نویس",
            "due_on": (date.today() + timedelta(days=2)).isoformat(),
            "publish": False,
        },
        headers=headers,
    )
    assert created.status_code == 201
    assert created.json()["published_at"] is None

    publish_url = f"/api/v1/assignments/{created.json()['id']}/publish"
    first = await client.post(publish_url, headers=headers)
    second = await client.post(publish_url, headers=headers)
    assert first.status_code == 200 and first.json()["published_at"] is not None
    assert second.json()["published_at"] == first.json()["published_at"]


@pytest.mark.asyncio
async def test_announcement_targets_only_a_taught_class(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    headers = _auth(data["teacher_id"], "teacher")

    ok = await client.post(
        "/api/v1/announcements",
        json={
            "class_id": str(data["class_a"]),
            "title": "آزمون هفته آینده",
            "body": "فصل ۳ را مرور کنید.",
        },
        headers=headers,
    )
    assert ok.status_code == 201, ok.text
    assert ok.json()["published_at"] is not None
    assert ok.json()["author_id"] == str(data["teacher_id"])

    blocked = await client.post(
        "/api/v1/announcements",
        json={
            "class_id": str(data["class_b"]),
            "title": "اطلاعیه",
            "body": "متن",
        },
        headers=headers,
    )
    assert blocked.status_code == 404
    assert blocked.json()["code"] == "class_not_found"


@pytest.mark.asyncio
async def test_recording_a_grade_writes_an_audit_trail(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    headers = _auth(data["teacher_id"], "teacher")
    payload = {
        "course_id": str(data["course_a"]),
        "student_id": str(data["student_id"]),
        "title": "آزمون فصل ۱",
        "value": 17.5,
        "scale": 20,
        "weight": 2,
        "assessed_on": date.today().isoformat(),
        "publish": False,
    }

    first = await client.post("/api/v1/grades", json=payload, headers=headers)
    assert first.status_code == 201, first.text
    assert first.json()["score"] == 17.5
    assert first.json()["published_at"] is None

    second = await client.post(
        "/api/v1/grades", json={**payload, "value": 19}, headers=headers
    )
    assert second.status_code == 201
    assert second.json()["id"] == first.json()["id"]
    assert second.json()["score"] == 19

    async with session_factory() as session:
        rows = (
            await session.scalars(
                select(AuditLog)
                .where(AuditLog.action == "grade.recorded")
                .order_by(AuditLog.created_at)
            )
        ).all()
    assert len(rows) == 2
    assert rows[0].extra["previous"] is None
    assert rows[0].extra["value"] == 17.5
    assert rows[1].extra["previous"] == 17.5
    assert rows[1].extra["value"] == 19
    assert "full_name" not in rows[1].extra


@pytest.mark.asyncio
async def test_grade_value_above_scale_is_rejected(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    response = await client.post(
        "/api/v1/grades",
        json={
            "course_id": str(data["course_a"]),
            "student_id": str(data["student_id"]),
            "title": "آزمون",
            "value": 21,
            "scale": 20,
            "weight": 1,
        },
        headers=_auth(data["teacher_id"], "teacher"),
    )
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


@pytest.mark.asyncio
async def test_grade_for_student_outside_the_class_is_not_found(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    async with session_factory() as session:
        stranger = User(
            email="stranger@test.example",
            password_hash="x",
            full_name="دانش‌آموز دیگر",
            role=Role.student,
        )
        session.add(stranger)
        await session.flush()
        other_student = Enrolment(
            student_user_id=stranger.id,
            class_id=data["class_b"],
            academic_year_id=data["year_id"],
            student_no="99009",
        )
        session.add(other_student)
        await session.commit()
        other_student_id = other_student.id

    response = await client.post(
        "/api/v1/grades",
        json={
            "course_id": str(data["course_a"]),
            "student_id": str(other_student_id),
            "title": "آزمون",
            "value": 15,
            "scale": 20,
            "weight": 1,
        },
        headers=_auth(data["teacher_id"], "teacher"),
    )
    assert response.status_code == 404
    assert response.json()["code"] == "student_not_found"


@pytest.mark.asyncio
async def test_dashboard_hides_unpublished_content(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    async with session_factory() as session:
        session.add_all(
            [
                Grade(
                    student_id=data["student_id"],
                    subject_id=(
                        await session.scalar(
                            select(TeachingAssignment.subject_id).where(
                                TeachingAssignment.id == data["course_a"]
                            )
                        )
                    ),
                    title="نمره پیش‌نویس",
                    score=20,
                    max_score=20,
                    term="term-1",
                    published_at=None,
                    recorded_at=utc_now(),
                )
            ]
        )
        await session.commit()

    response = await client.get(
        "/api/v1/dashboard", headers=_auth(data["student_user_id"], "student")
    )
    assert response.status_code == 200, response.text
    assert response.json()["progress"] == []
    assert response.json()["stats"]["average"] is None
