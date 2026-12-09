from fastapi import APIRouter

from app.api.routes import alerts, audit, auth, health, machines, simulator, users

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(audit.router)
api_router.include_router(machines.router)
api_router.include_router(alerts.router)
api_router.include_router(simulator.router)
