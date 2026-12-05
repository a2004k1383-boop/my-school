"""Teacher write endpoints for assignments, announcements, and grades."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_session
from app.models.user import User
from app.schemas.teaching import (
    AnnouncementCreate,
    AnnouncementRead,
    AssignmentCreate,
    AssignmentRead,
    GradeCreate,
    GradeRead,
)
from app.services import teaching_service

router = APIRouter(tags=["teaching"])


@router.post(
    "/assignments",
    response_model=AssignmentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an assignment for a course the teacher teaches",
)
async def create_assignment(
    payload: AssignmentCreate,
    user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session),
) -> AssignmentRead:
    assignment = await teaching_service.create_assignment(session, user, payload)
    return AssignmentRead.model_validate(assignment)


@router.post(
    "/assignments/{assignment_id}/publish",
    response_model=AssignmentRead,
    summary="Publish a draft assignment (idempotent)",
)
async def publish_assignment(
    assignment_id: uuid.UUID,
    user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session),
) -> AssignmentRead:
    assignment = await teaching_service.publish_assignment(session, user, assignment_id)
    return AssignmentRead.model_validate(assignment)


@router.post(
    "/announcements",
    response_model=AnnouncementRead,
    status_code=status.HTTP_201_CREATED,
    summary="Publish or draft an announcement for a taught class",
)
async def create_announcement(
    payload: AnnouncementCreate,
    user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session),
) -> AnnouncementRead:
    announcement = await teaching_service.create_announcement(session, user, payload)
    return AnnouncementRead.model_validate(announcement)


@router.post(
    "/announcements/{announcement_id}/publish",
    response_model=AnnouncementRead,
    summary="Publish a draft announcement (idempotent)",
)
async def publish_announcement(
    announcement_id: uuid.UUID,
    user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session),
) -> AnnouncementRead:
    announcement = await teaching_service.publish_announcement(session, user, announcement_id)
    return AnnouncementRead.model_validate(announcement)


@router.post(
    "/grades",
    response_model=GradeRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record or update a grade for a student in a taught course",
)
async def record_grade(
    payload: GradeCreate,
    user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session),
) -> GradeRead:
    grade = await teaching_service.record_grade(session, user, payload)
    return GradeRead.model_validate(grade)
