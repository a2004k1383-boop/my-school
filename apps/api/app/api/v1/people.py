"""Relationship-scoped read endpoints for the school structure (F-003)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_scope
from app.db.session import get_session
from app.models.user import User
from app.schemas.people import (
    ChildSummary,
    RosterEntry,
    StructureResponse,
    StudentDetail,
    TaughtClass,
)
from app.services import people_service
from app.services.people_service import Scope

router = APIRouter(prefix="/people", tags=["people"])


@router.get(
    "/structure",
    response_model=StructureResponse,
    summary="Active academic year, periods and the caller's own scope",
)
async def structure(
    user: Annotated[User, Depends(get_current_user)],
    scope: Annotated[Scope, Depends(get_scope)],
    session: AsyncSession = Depends(get_session),
) -> StructureResponse:
    return await people_service.structure(session, user, scope)


@router.get(
    "/me/children",
    response_model=list[ChildSummary],
    summary="Children linked to the signed-in parent",
)
async def my_children(
    user: Annotated[User, Depends(get_current_user)],
    scope: Annotated[Scope, Depends(get_scope)],
    session: AsyncSession = Depends(get_session),
) -> list[ChildSummary]:
    return await people_service.children(session, user, scope)


@router.get(
    "/me/classes",
    response_model=list[TaughtClass],
    summary="Classes the signed-in teacher teaches or leads",
)
async def my_classes(
    user: Annotated[User, Depends(get_current_user)],
    scope: Annotated[Scope, Depends(get_scope)],
    session: AsyncSession = Depends(get_session),
) -> list[TaughtClass]:
    return await people_service.taught_classes(session, user, scope)


@router.get(
    "/classes/{class_id}/students",
    response_model=list[RosterEntry],
    summary="Roster (name and student number only) of a class the teacher teaches",
)
async def class_roster(
    class_id: uuid.UUID,
    user: Annotated[User, Depends(get_current_user)],
    scope: Annotated[Scope, Depends(get_scope)],
    session: AsyncSession = Depends(get_session),
) -> list[RosterEntry]:
    return await people_service.class_roster(session, user, scope, class_id)


@router.get(
    "/students/{student_id}",
    response_model=StudentDetail,
    summary="Class and subjects of a student in the caller's scope",
)
async def student_detail(
    student_id: uuid.UUID,
    user: Annotated[User, Depends(get_current_user)],
    scope: Annotated[Scope, Depends(get_scope)],
    session: AsyncSession = Depends(get_session),
) -> StudentDetail:
    return await people_service.student_detail(session, user, scope, student_id)
