from fastapi import APIRouter
from app.api.routes.health import router as health_router
from app.api.routes.telemetry import router as telemetry_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(telemetry_router)
