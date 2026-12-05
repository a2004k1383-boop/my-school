"""Provision the school structure from a JSON file (F-003, FR-PPL-008).

There is no administrator role in this release, so classes, enrolments, parent
links and teaching assignments are loaded by this audited script. It validates
the whole file first and only then writes in one transaction, so a bad file
leaves the database untouched. Re-running the same file changes nothing and
still writes one ``structure.provision`` audit row.

Usage::

    python scripts/provision_structure.py scripts/fixtures/structure.demo.json
    python scripts/provision_structure.py <file> --dry-run

Exit codes: ``0`` applied (or dry run), ``2`` invalid file or unknown account.
"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.models.school import (
    AcademicYear,
    AcademicYearStatus,
    Enrolment,
    EnrolmentStatus,
    ParentLink,
    Period,
    SchoolClass,
    Subject,
    TeachingAssignment,
)
from app.models.user import Role, User

RELATIONSHIPS = {"mother", "father", "guardian"}


class StructureError(Exception):
    """The file cannot be applied; nothing was written."""


def _date(value: Any, field: str) -> date:
    try:
        return date.fromisoformat(str(value))
    except ValueError as exc:
        raise StructureError(f"{field}: expected an ISO date, got {value!r}") from exc


def _require(data: dict[str, Any], key: str, where: str) -> Any:
    if key not in data:
        raise StructureError(f"{where}: missing {key!r}")
    return data[key]


def validate(document: dict[str, Any]) -> None:
    """Check shape and internal consistency before any database write."""
    year = _require(document, "academic_year", "file")
    if not isinstance(year, dict):
        raise StructureError("academic_year: expected an object")
    _require(year, "title", "academic_year")
    starts_on = _date(_require(year, "starts_on", "academic_year"), "academic_year.starts_on")
    ends_on = _date(_require(year, "ends_on", "academic_year"), "academic_year.ends_on")
    if starts_on >= ends_on:
        raise StructureError("academic_year: starts_on must precede ends_on")
    if year.get("status", "active") not in {"planned", "active"}:
        raise StructureError("academic_year.status: planned or active")

    numbers: set[int] = set()
    for period in document.get("periods", []):
        number = int(_require(period, "number", "period"))
        if number < 1 or number > 8 or number in numbers:
            raise StructureError(f"periods: number {number} is out of range or duplicated")
        numbers.add(number)
        if str(_require(period, "starts_at", "period")) >= str(
            _require(period, "ends_at", "period")
        ):
            raise StructureError(f"periods: period {number} must start before it ends")

    class_names: set[str] = set()
    for row in document.get("classes", []):
        name = str(_require(row, "name", "class"))
        if name in class_names:
            raise StructureError(f"classes: duplicate class {name!r}")
        class_names.add(name)
        grade = int(_require(row, "grade_level", "class"))
        if grade < 1 or grade > 12:
            raise StructureError(f"classes: grade level {grade} is out of range")

    enrolments: set[str] = set()
    student_emails: set[str] = set()
    for row in document.get("enrolments", []):
        email = str(_require(row, "student", "enrolment")).lower()
        if email in enrolments:
            raise StructureError(f"enrolments: duplicate student {email!r}")
        enrolments.add(email)
        student_emails.add(email)
        if str(_require(row, "class", "enrolment")) not in class_names:
            raise StructureError(f"enrolments: unknown class for {email}")

    pairs: set[tuple[str, str]] = set()
    for row in document.get("parent_links", []):
        parent = str(_require(row, "parent", "parent_link")).lower()
        student = str(_require(row, "student", "parent_link")).lower()
        if (parent, student) in pairs:
            raise StructureError(f"parent_links: duplicate link {parent} -> {student}")
        pairs.add((parent, student))
        if str(row.get("relationship", "guardian")) not in RELATIONSHIPS:
            raise StructureError("parent_links: relationship must be mother, father or guardian")

    taught: set[tuple[str, str]] = set()
    for row in document.get("teaching_assignments", []):
        key = (
            str(_require(row, "class", "teaching_assignment")),
            str(_require(row, "subject", "teaching_assignment")),
        )
        if key in taught:
            raise StructureError(f"teaching_assignments: duplicate {key[0]} / {key[1]}")
        taught.add(key)


async def _users_by_email(
    session: AsyncSession, emails: set[str]
) -> dict[str, User]:
    if not emails:
        return {}
    rows = (
        await session.scalars(select(User).where(User.email.in_(sorted(emails))))
    ).all()
    found = {user.email: user for user in rows}
    missing = emails - set(found)
    if missing:
        raise StructureError(f"unknown accounts: {', '.join(sorted(missing))}")
    return found


def _check_role(user: User, role: Role, where: str) -> None:
    if user.role is not role:
        raise StructureError(f"{where}: {user.email} is not a {role.value}")


async def apply_structure(
    session: AsyncSession, document: dict[str, Any], source: str
) -> dict[str, int]:
    """Apply a validated file in one transaction and write one audit row."""
    validate(document)

    year_data = document["academic_year"]
    emails: set[str] = set()
    for row in document.get("enrolments", []):
        emails.add(str(row["student"]).lower())
    for row in document.get("parent_links", []):
        emails.add(str(row["parent"]).lower())
        emails.add(str(row["student"]).lower())
    for row in document.get("teaching_assignments", []):
        emails.add(str(row["teacher"]).lower())
    for row in document.get("classes", []):
        if row.get("homeroom_teacher"):
            emails.add(str(row["homeroom_teacher"]).lower())

    users = await _users_by_email(session, emails)

    for row in document.get("enrolments", []):
        _check_role(users[str(row["student"]).lower()], Role.student, "enrolment")
    for row in document.get("parent_links", []):
        _check_role(users[str(row["parent"]).lower()], Role.parent, "parent_link")
        _check_role(users[str(row["student"]).lower()], Role.student, "parent_link")
    for row in document.get("teaching_assignments", []):
        _check_role(users[str(row["teacher"]).lower()], Role.teacher, "teaching_assignment")
    for row in document.get("classes", []):
        if row.get("homeroom_teacher"):
            _check_role(
                users[str(row["homeroom_teacher"]).lower()], Role.teacher, "homeroom"
            )

    status = AcademicYearStatus(year_data.get("status", "active"))
    starts_on = _date(year_data["starts_on"], "academic_year.starts_on")
    ends_on = _date(year_data["ends_on"], "academic_year.ends_on")
    year = await session.scalar(
        select(AcademicYear).where(AcademicYear.title == str(year_data["title"]))
    )
    if year is None:
        year = AcademicYear(
            title=str(year_data["title"]),
            starts_on=starts_on,
            ends_on=ends_on,
            status=status,
        )
        session.add(year)
        await session.flush()
    if status is AcademicYearStatus.active:
        for other in await session.scalars(
            select(AcademicYear).where(
                AcademicYear.status == AcademicYearStatus.active,
                AcademicYear.id != year.id,
            )
        ):
            other.status = AcademicYearStatus.archived
    year.starts_on = starts_on
    year.ends_on = ends_on
    year.status = status
    await session.flush()

    counts = {
        "periods": 0,
        "classes": 0,
        "enrolments": 0,
        "parent_links": 0,
        "teaching_assignments": 0,
    }

    for row in document.get("periods", []):
        period = await session.scalar(
            select(Period).where(
                Period.academic_year_id == year.id,
                Period.number == int(row["number"]),
            )
        )
        if period is None:
            period = Period(academic_year_id=year.id, number=int(row["number"]))
            session.add(period)
        period.starts_at = str(row["starts_at"])
        period.ends_at = str(row["ends_at"])
        counts["periods"] += 1
    await session.flush()

    classes: dict[str, SchoolClass] = {}
    for row in document.get("classes", []):
        name = str(row["name"])
        school_class = await session.scalar(
            select(SchoolClass).where(
                SchoolClass.academic_year_id == year.id, SchoolClass.name == name
            )
        )
        if school_class is None:
            school_class = SchoolClass(academic_year_id=year.id, name=name)
            session.add(school_class)
        school_class.grade_level = int(row["grade_level"])
        school_class.room = row.get("room")
        school_class.homeroom_teacher_id = (
            users[str(row["homeroom_teacher"]).lower()].id
            if row.get("homeroom_teacher")
            else school_class.homeroom_teacher_id
        )
        classes[name] = school_class
        counts["classes"] += 1
    await session.flush()

    subjects: dict[str, Subject] = {}
    for row in document.get("teaching_assignments", []):
        subject_name = str(row["subject"])
        if subject_name not in subjects:
            subject = await session.scalar(
                select(Subject).where(Subject.name == subject_name)
            )
            if subject is None:
                subject = Subject(name=subject_name)
                session.add(subject)
                await session.flush()
            subjects[subject_name] = subject
    await session.flush()

    for row in document.get("enrolments", []):
        student = users[str(row["student"]).lower()]
        school_class = classes[str(row["class"])]
        enrolment = await session.scalar(
            select(Enrolment).where(
                Enrolment.student_user_id == student.id,
                Enrolment.academic_year_id == year.id,
            )
        )
        if enrolment is None:
            enrolment = Enrolment(
                student_user_id=student.id,
                academic_year_id=year.id,
                class_id=school_class.id,
                student_no=str(row["student_no"]),
            )
            session.add(enrolment)
        enrolment.class_id = school_class.id
        enrolment.student_no = str(row["student_no"])
        enrolment.enrolled_on = _date(
            row.get("enrolled_on", year.starts_on.isoformat()), "enrolment.enrolled_on"
        )
        enrolment.status = EnrolmentStatus(row.get("status", "active"))
        counts["enrolments"] += 1
    await session.flush()

    for row in document.get("parent_links", []):
        parent = users[str(row["parent"]).lower()]
        student = users[str(row["student"]).lower()]
        link = await session.scalar(
            select(ParentLink).where(
                ParentLink.parent_user_id == parent.id,
                ParentLink.student_user_id == student.id,
            )
        )
        if link is None:
            session.add(
                ParentLink(
                    parent_user_id=parent.id,
                    student_user_id=student.id,
                    relationship=str(row.get("relationship", "guardian")),
                )
            )
        else:
            link.relationship = str(row.get("relationship", "guardian"))
        counts["parent_links"] += 1

    for row in document.get("teaching_assignments", []):
        school_class = classes[str(row["class"])]
        subject = subjects[str(row["subject"])]
        teacher = users[str(row["teacher"]).lower()]
        teaching = await session.scalar(
            select(TeachingAssignment).where(
                TeachingAssignment.class_id == school_class.id,
                TeachingAssignment.subject_id == subject.id,
            )
        )
        if teaching is None:
            session.add(
                TeachingAssignment(
                    class_id=school_class.id,
                    subject_id=subject.id,
                    teacher_user_id=teacher.id,
                )
            )
        else:
            teaching.teacher_user_id = teacher.id
        counts["teaching_assignments"] += 1

    session.add(
        AuditLog(
            actor_id=None,
            action="structure.provision",
            target_type="academic_year",
            target_id=str(year.id),
            extra={
                "actor": f"maintainer:{getpass.getuser()}",
                "source": Path(source).name,
                "counts": counts,
                "timezone": str(document.get("timezone", "")),
            },
        )
    )
    await session.commit()
    return counts


def load_file(path: str) -> dict[str, Any]:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise StructureError(f"cannot read {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise StructureError(f"{path} is not valid JSON: {exc}") from exc


async def _run(path: str, dry_run: bool) -> int:
    from app.db.session import SessionLocal

    document = load_file(path)
    validate(document)
    if dry_run:
        print(json.dumps({"validated": True, "dry_run": True}, ensure_ascii=False))
        return 0
    async with SessionLocal() as session:
        counts = await apply_structure(session, document, path)
    print(json.dumps({"validated": True, "counts": counts}, ensure_ascii=False))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Provision the school structure (F-003)")
    parser.add_argument("file", help="path to the structure JSON file")
    parser.add_argument("--dry-run", action="store_true", help="validate only, write nothing")
    args = parser.parse_args(argv)
    try:
        return asyncio.run(_run(args.file, args.dry_run))
    except StructureError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
