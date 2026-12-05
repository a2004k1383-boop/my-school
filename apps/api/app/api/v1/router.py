"""Version 1 API router."""

from fastapi import APIRouter

from app.api.v1 import auth, dashboard, health, people, teaching

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(people.router)
api_router.include_router(teaching.router)
