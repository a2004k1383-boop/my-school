"""Authorization tests for the relationship-scoped ``/people`` endpoints (F-003).

Two families and two classes are seeded so every test can assert both the
positive case and that a foreign identifier is reported exactly like an
unknown one.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.security import create_access_token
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

Structure = dict[str, Any]


def _auth(user_id: uuid.UUID, role: str) -> dict[str, str]:
    token, _ = create_access_token(user_id, role)
    return {"Authorization": f"Bearer {token}"}


async def _user(session: AsyncSession, email: str, name: str, role: Role) -> User:
    user = User(email=email, password_hash="x", full_name=name, role=role)
    session.add(user)
    await session.flush()
    return user


async def _seed(session_factory: async_sessionmaker[AsyncSession]) -> Structure:
    async with session_factory() as session:
        year = AcademicYear(
            title="۱۴۰۴–۱۴۰۵",
            starts_on=date(2025, 9, 23),
            ends_on=date(2026, 6, 20),
            status=AcademicYearStatus.active,
        )
        session.add(year)
        await session.flush()
        session.add(Period(academic_year_id=year.id, number=1, starts_at="08:00", ends_at="08:45"))

        teacher = await _user(session, "teacher@test.example", "رضا کریمی", Role.teacher)
        other_teacher = await _user(
            session, "other@test.example", "زهرا رضایی", Role.teacher
        )
        parent_a = await _user(session, "parent-a@test.example", "مریم احمدی", Role.parent)
        parent_b = await _user(session, "parent-b@test.example", "سمیه نادری", Role.parent)
        student_a = await _user(session, "student-a@test.example", "علی احمدی", Role.student)
        student_b = await _user(session, "student-b@test.example", "سارا نادری", Role.student)

        class_a = SchoolClass(
            academic_year_id=year.id,
            name="نهم — الف",
            grade_level=9,
            room="۱۰۱",
            homeroom_teacher_id=teacher.id,
        )
        class_b = SchoolClass(
            academic_year_id=year.id,
            name="نهم — ب",
            grade_level=9,
            room="۱۰۲",
            homeroom_teacher_id=other_teacher.id,
        )
        subject = Subject(name="ریاضی")
        session.add_all([class_a, class_b, subject])
        await session.flush()

        session.add_all(
            [
                TeachingAssignment(
                    class_id=class_a.id,
                    subject_id=subject.id,
                    teacher_user_id=teacher.id,
                ),
                Enrolment(
                    student_user_id=student_a.id,
                    class_id=class_a.id,
                    academic_year_id=year.id,
                    student_no="99001",
                ),
                Enrolment(
                    student_user_id=student_b.id,
                    class_id=class_b.id,
                    academic_year_id=year.id,
                    student_no="99002",
                ),
                ParentLink(
                    parent_user_id=parent_a.id,
                    student_user_id=student_a.id,
                    relationship="mother",
                ),
                ParentLink(
                    parent_user_id=parent_b.id,
                    student_user_id=student_b.id,
                    relationship="father",
                ),
            ]
        )
        await session.commit()

        return {
            "year_id": year.id,
            "teacher_id": teacher.id,
            "other_teacher_id": other_teacher.id,
            "parent_a_id": parent_a.id,
            "parent_b_id": parent_b.id,
            "student_a_id": student_a.id,
            "student_b_id": student_b.id,
            "class_a": class_a.id,
            "class_b": class_b.id,
        }


@pytest.mark.asyncio
async def test_parent_sees_only_the_linked_child(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    response = await client.get(
        "/api/v1/people/me/children", headers=_auth(data["parent_a_id"], "parent")
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body) == 1
    assert body[0]["full_name"] == "علی احمدی"
    assert body[0]["student_id"] == str(data["student_a_id"])
    assert body[0]["class"]["name"] == "نهم — الف"
    assert body[0]["homeroom_teacher_name"] == "رضا کریمی"


@pytest.mark.asyncio
async def test_foreign_student_is_indistinguishable_from_unknown(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    headers = _auth(data["parent_a_id"], "parent")

    foreign = await client.get(
        f"/api/v1/people/students/{data['student_b_id']}", headers=headers
    )
    unknown = await client.get(f"/api/v1/people/students/{uuid.uuid4()}", headers=headers)

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert foreign.json()["code"] == "student_not_found"


@pytest.mark.asyncio
async def test_parent_can_read_linked_child(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    response = await client.get(
        f"/api/v1/people/students/{data['student_a_id']}",
        headers=_auth(data["parent_a_id"], "parent"),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["class"]["name"] == "نهم — الف"
    assert [(row["name"], row["teacher_name"]) for row in body["subjects"]] == [
        ("ریاضی", "رضا کریمی")
    ]


@pytest.mark.asyncio
async def test_teacher_lists_only_taught_classes(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    response = await client.get(
        "/api/v1/people/me/classes", headers=_auth(data["teacher_id"], "teacher")
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert [row["name"] for row in body] == ["نهم — الف"]
    assert body[0]["is_homeroom"] is True
    assert [subject["name"] for subject in body[0]["subjects"]] == ["ریاضی"]


@pytest.mark.asyncio
async def test_roster_redacts_contact_data_and_hides_foreign_class(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    headers = _auth(data["teacher_id"], "teacher")

    roster = await client.get(
        f"/api/v1/people/classes/{data['class_a']}/students", headers=headers
    )
    assert roster.status_code == 200, roster.text
    entries = roster.json()
    assert len(entries) == 1
    assert set(entries[0]) == {"student_id", "full_name", "student_no"}
    assert entries[0]["student_no"] == "99001"

    foreign = await client.get(
        f"/api/v1/people/classes/{data['class_b']}/students", headers=headers
    )
    assert foreign.status_code == 404
    assert foreign.json()["code"] == "class_not_found"


@pytest.mark.asyncio
async def test_teacher_reads_student_of_a_taught_class_only(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    headers = _auth(data["teacher_id"], "teacher")

    own = await client.get(
        f"/api/v1/people/students/{data['student_a_id']}", headers=headers
    )
    assert own.status_code == 200, own.text
    assert own.json()["class"]["name"] == "نهم — الف"

    foreign = await client.get(
        f"/api/v1/people/students/{data['student_b_id']}", headers=headers
    )
    assert foreign.status_code == 404


@pytest.mark.asyncio
async def test_wrong_role_is_forbidden(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)

    classes = await client.get(
        "/api/v1/people/me/classes", headers=_auth(data["parent_a_id"], "parent")
    )
    assert classes.status_code == 403
    assert classes.json()["code"] == "forbidden"

    children = await client.get(
        "/api/v1/people/me/children", headers=_auth(data["teacher_id"], "teacher")
    )
    assert children.status_code == 403


@pytest.mark.asyncio
async def test_structure_returns_active_year_and_own_scope(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    response = await client.get(
        "/api/v1/people/structure", headers=_auth(data["student_a_id"], "student")
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["academic_year"]["title"] == "۱۴۰۴–۱۴۰۵"
    assert body["academic_year"]["status"] == "active"
    assert [period["number"] for period in body["periods"]] == [1]
    assert body["scope"]["kind"] == "student"
    assert body["scope"]["student"]["class"]["name"] == "نهم — الف"


@pytest.mark.asyncio
async def test_unauthenticated_request_is_401(client: AsyncClient) -> None:
    for path in (
        "/api/v1/people/structure",
        "/api/v1/people/me/children",
        "/api/v1/people/me/classes",
        f"/api/v1/people/classes/{uuid.uuid4()}/students",
        f"/api/v1/people/students/{uuid.uuid4()}",
    ):
        response = await client.get(path)
        assert response.status_code == 401, path


@pytest.mark.asyncio
async def test_denial_is_audited_without_personal_data(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    data = await _seed(session_factory)
    await client.get(
        f"/api/v1/people/classes/{data['class_b']}/students",
        headers=_auth(data["teacher_id"], "teacher"),
    )

    async with session_factory() as session:
        rows = (
            await session.scalars(
                select(AuditLog).where(AuditLog.action == "security.denied")
            )
        ).all()
    assert len(rows) == 1
    assert rows[0].target_id == "GET /people/classes/{class_id}/students"
    assert rows[0].extra == {"outcome": "class_not_found", "role": "teacher"}
