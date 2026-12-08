"""Main API router that groups the router of every domain."""

from fastapi import APIRouter

from app.routers import auth, health, users

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
