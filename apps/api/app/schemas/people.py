"""Response schemas for the relationship-scoped ``/people`` endpoints (F-003)."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AcademicYearStatusLiteral = Literal["planned", "active", "archived"]


class AcademicYearSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    starts_on: date
    ends_on: date
    status: AcademicYearStatusLiteral


class PeriodSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    number: int
    starts_at: str
    ends_at: str


class SubjectSummary(BaseModel):
    id: uuid.UUID
    name: str


class SubjectWithTeacher(SubjectSummary):
    teacher_name: str | None


class ClassSummary(BaseModel):
    id: uuid.UUID
    name: str
    grade_level: int
    room: str | None


class ChildSummary(BaseModel):
    """One linked child. ``class`` is aliased because it is a Python keyword."""

    student_id: uuid.UUID
    full_name: str
    student_no: str
    school_class: ClassSummary | None = Field(
        default=None, alias="class", serialization_alias="class"
    )
    homeroom_teacher_name: str | None

    model_config = ConfigDict(populate_by_name=True)


class TaughtClass(BaseModel):
    id: uuid.UUID
    name: str
    grade_level: int
    room: str | None
    is_homeroom: bool
    subjects: list[SubjectSummary]


class RosterEntry(BaseModel):
    student_id: uuid.UUID
    full_name: str
    student_no: str


class StudentDetail(BaseModel):
    student_id: uuid.UUID
    full_name: str
    student_no: str
    school_class: ClassSummary | None = Field(
        default=None, alias="class", serialization_alias="class"
    )
    subjects: list[SubjectWithTeacher]

    model_config = ConfigDict(populate_by_name=True)


class ScopeSummary(BaseModel):
    kind: Literal["parent", "student", "teacher"]
    children: list[ChildSummary] | None = None
    classes: list[TaughtClass] | None = None
    student: StudentDetail | None = None


class StructureResponse(BaseModel):
    academic_year: AcademicYearSummary | None
    periods: list[PeriodSummary]
    scope: ScopeSummary
