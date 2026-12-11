"""Main API router that groups the router of every domain."""

from fastapi import APIRouter

from app.routers import auth, buses, favorites, health, notifications, recents, routes, stops, trips, users

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(notifications.router)
api_router.include_router(routes.router)
api_router.include_router(stops.router)
api_router.include_router(trips.router)
api_router.include_router(favorites.router)
api_router.include_router(recents.router)
api_router.include_router(buses.router)
