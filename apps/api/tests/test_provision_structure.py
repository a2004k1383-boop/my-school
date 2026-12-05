"""Provisioning script tests (F-003, FR-PPL-008)."""

from __future__ import annotations

from datetime import date
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.audit_log import AuditLog
from app.models.school import (
    AcademicYear,
    AcademicYearStatus,
    Enrolment,
    ParentLink,
    Period,
    SchoolClass,
    TeachingAssignment,
)
from app.models.user import Role, User
from scripts.provision_structure import StructureError, apply_structure

Document = dict[str, Any]


async def _seed_users(session_factory: async_sessionmaker[AsyncSession]) -> None:
    async with session_factory() as session:
        session.add_all(
            [
                User(
                    email="teacher@test.example",
                    password_hash="x",
                    full_name="رضا کریمی",
                    role=Role.teacher,
                ),
                User(
                    email="parent@test.example",
                    password_hash="x",
                    full_name="مریم احمدی",
                    role=Role.parent,
                ),
                User(
                    email="student-a@test.example",
                    password_hash="x",
                    full_name="علی احمدی",
                    role=Role.student,
                ),
                User(
                    email="student-b@test.example",
                    password_hash="x",
                    full_name="سارا محمدی",
                    role=Role.student,
                ),
            ]
        )
        await session.commit()


def _document() -> Document:
    return {
        "academic_year": {
            "title": "۱۴۰۴–۱۴۰۵",
            "starts_on": "2025-09-23",
            "ends_on": "2026-06-20",
            "status": "active",
        },
        "periods": [{"number": 1, "starts_at": "08:00", "ends_at": "08:45"}],
        "classes": [
            {
                "name": "نهم — الف",
                "grade_level": 9,
                "room": "۱۰۱",
                "homeroom_teacher": "teacher@test.example",
            }
        ],
        "enrolments": [
            {"student": "student-a@test.example", "class": "نهم — الف", "student_no": "99001"},
            {"student": "student-b@test.example", "class": "نهم — الف", "student_no": "99002"},
        ],
        "parent_links": [
            {
                "parent": "parent@test.example",
                "student": "student-a@test.example",
                "relationship": "mother",
            }
        ],
        "teaching_assignments": [
            {
                "class": "نهم — الف",
                "subject": "ریاضی",
                "teacher": "teacher@test.example",
            }
        ],
    }


async def _counts(session_factory: async_sessionmaker[AsyncSession]) -> dict[str, int]:
    async with session_factory() as session:
        return {
            "years": await session.scalar(select(func.count()).select_from(AcademicYear)) or 0,
            "classes": await session.scalar(select(func.count()).select_from(SchoolClass)) or 0,
            "periods": await session.scalar(select(func.count()).select_from(Period)) or 0,
            "enrolments": await session.scalar(select(func.count()).select_from(Enrolment)) or 0,
            "links": await session.scalar(select(func.count()).select_from(ParentLink)) or 0,
            "teaching": await session.scalar(
                select(func.count()).select_from(TeachingAssignment)
            )
            or 0,
        }


@pytest.mark.asyncio
async def test_running_twice_is_idempotent_and_audited_once_per_run(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    await _seed_users(session_factory)
    first = _document()
    second = _document()

    async with session_factory() as session:
        counts = await apply_structure(session, first, "structure.demo.json")
    before = await _counts(session_factory)

    async with session_factory() as session:
        again = await apply_structure(session, second, "structure.demo.json")
    after = await _counts(session_factory)

    assert counts == again
    assert before == after
    assert before == {
        "years": 1,
        "classes": 1,
        "periods": 1,
        "enrolments": 2,
        "links": 1,
        "teaching": 1,
    }

    async with session_factory() as session:
        audits = (
            await session.scalars(
                select(AuditLog).where(AuditLog.action == "structure.provision")
            )
        ).all()
    assert len(audits) == 2
    assert audits[0].extra["source"] == "structure.demo.json"
    assert audits[0].extra["counts"]["enrolments"] == 2
    assert audits[0].actor_id is None
    assert "نام" not in str(audits[0].extra)


@pytest.mark.asyncio
async def test_duplicate_enrolment_is_rejected_before_any_write(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    await _seed_users(session_factory)
    document = _document()
    document["enrolments"].append(
        {"student": "student-a@test.example", "class": "نهم — الف", "student_no": "99003"}
    )

    async with session_factory() as session:
        with pytest.raises(StructureError):
            await apply_structure(session, document, "bad.json")

    assert await _counts(session_factory) == {
        "years": 0,
        "classes": 0,
        "periods": 0,
        "enrolments": 0,
        "links": 0,
        "teaching": 0,
    }


@pytest.mark.asyncio
async def test_unknown_email_and_wrong_role_are_rejected(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    await _seed_users(session_factory)

    unknown = _document()
    unknown["enrolments"][0]["student"] = "nobody@test.example"
    async with session_factory() as session:
        with pytest.raises(StructureError, match="unknown accounts"):
            await apply_structure(session, unknown, "bad.json")

    wrong_role = _document()
    wrong_role["classes"][0]["homeroom_teacher"] = "parent@test.example"
    async with session_factory() as session:
        with pytest.raises(StructureError, match="not a teacher"):
            await apply_structure(session, wrong_role, "bad.json")


@pytest.mark.asyncio
async def test_activating_a_year_archives_the_previous_one(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    await _seed_users(session_factory)
    async with session_factory() as session:
        session.add(
            AcademicYear(
                title="۱۴۰۳–۱۴۰۴",
                starts_on=date(2024, 9, 22),
                ends_on=date(2025, 6, 20),
                status=AcademicYearStatus.active,
            )
        )
        await session.commit()

    async with session_factory() as session:
        await apply_structure(session, _document(), "structure.demo.json")

    async with session_factory() as session:
        rows = (
            await session.scalars(select(AcademicYear).order_by(AcademicYear.title))
        ).all()
    statuses = {row.title: row.status for row in rows}
    assert statuses == {
        "۱۴۰۳–۱۴۰۴": AcademicYearStatus.archived,
        "۱۴۰۴–۱۴۰۵": AcademicYearStatus.active,
    }
