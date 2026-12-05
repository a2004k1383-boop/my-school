"""Request/response schemas for teacher-authored content (F-005, F-006, F-007)."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class AssignmentCreate(BaseModel):
    """An assignment for one taught course; the due date is a local school day."""

    course_id: uuid.UUID
    title: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    due_on: date
    publish: bool = False

    @field_validator("title", "description")
    @classmethod
    def _clean_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.split())
        return cleaned or None


class AssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    course_id: uuid.UUID
    title: str
    description: str | None
    due_at: datetime
    published_at: datetime | None


class AnnouncementCreate(BaseModel):
    class_id: uuid.UUID
    title: str = Field(min_length=2, max_length=150)
    body: str = Field(min_length=1, max_length=5000)
    publish: bool = True

    @field_validator("title")
    @classmethod
    def _clean_title(cls, value: str) -> str:
        return " ".join(value.split())

    @field_validator("body")
    @classmethod
    def _clean_body(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Body must not be empty")
        return cleaned


class AnnouncementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    class_id: uuid.UUID | None
    author_id: uuid.UUID | None
    title: str
    body: str
    published_at: datetime | None


class GradeCreate(BaseModel):
    """A grade for one student in one taught course (class + subject)."""

    course_id: uuid.UUID
    student_id: uuid.UUID
    title: str = Field(min_length=1, max_length=150)
    value: float = Field(ge=0)
    scale: float = Field(gt=0, le=100)
    weight: float = Field(gt=0, le=10)
    term: str = Field(default="term-1", min_length=1, max_length=20)
    assessed_on: date | None = None
    publish: bool = False

    @field_validator("title")
    @classmethod
    def _clean_title(cls, value: str) -> str:
        return " ".join(value.split())

    @model_validator(mode="after")
    def _value_within_scale(self) -> GradeCreate:
        if self.value > self.scale:
            raise ValueError("value must not exceed scale")
        return self


class GradeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_id: uuid.UUID
    subject_id: uuid.UUID
    title: str | None
    score: float
    max_score: float
    weight: float
    term: str
    assessment_on: date | None
    recorded_at: datetime
    published_at: datetime | None
