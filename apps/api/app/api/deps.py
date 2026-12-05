"""Shared authentication dependencies for protected endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.security import TokenError, decode_access_token
from app.db.session import get_session
from app.models.user import User
from app.services import auth_service, people_service
from app.services.people_service import Scope

bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)] = None,
    session: AsyncSession = Depends(get_session),
) -> User:
    """Resolve the bearer token to an active user or raise a 401/403 problem."""
    if credentials is None:
        raise AppError("unauthorized", 401, "Unauthorized", "برای دسترسی باید وارد شوید.")
    try:
        payload = decode_access_token(credentials.credentials)
    except TokenError as exc:
        raise AppError(exc.code, 401, "Unauthorized", "نشست شما منقضی شده است.") from exc

    try:
        user_id = uuid.UUID(str(payload["sub"]))
    except (KeyError, ValueError) as exc:
        raise AppError("invalid_token", 401, "Unauthorized", "توکن نامعتبر است.") from exc

    user = await auth_service.get_user_by_id(session, user_id)
    if user is None:
        raise AppError("invalid_token", 401, "Unauthorized", "توکن نامعتبر است.")
    if not user.is_active:
        raise AppError("account_disabled", 403, "Account disabled", "این حساب غیرفعال شده است.")
    return user


async def get_scope(
    user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session),
) -> Scope:
    """Resolve the caller's stored relationships once per request (F-003)."""
    return await people_service.resolve_scope(session, user)
