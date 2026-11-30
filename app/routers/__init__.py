from fastapi import APIRouter

from app.routers import auth, bus_routes, buses, favorites, health, notifications, recents, stops, trips, users

api_router = APIRouter()

for module in (health, auth, users, notifications, bus_routes, stops, buses, trips, favorites, recents):
    api_router.include_router(module.router)
