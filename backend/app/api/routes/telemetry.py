from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.db import get_db
from app.models.telemetry import TelemetryReading
from app.schemas.telemetry import TelemetryReadingCreate, TelemetryReadingRead

router = APIRouter(prefix="/telemetry", tags=["telemetry"])

@router.post("/readings", response_model=TelemetryReadingRead, status_code=status.HTTP_201_CREATED)
def create_reading(payload: TelemetryReadingCreate, db: Session = Depends(get_db)) -> TelemetryReading:
    reading = TelemetryReading(**payload.model_dump())
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading

@router.get("/readings", response_model=list[TelemetryReadingRead])
def list_readings(
    asset_id: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[TelemetryReading]:
    stmt = select(TelemetryReading).order_by(TelemetryReading.id.desc()).limit(limit)
    if asset_id:
        stmt = stmt.where(TelemetryReading.asset_id == asset_id)
    return list(db.scalars(stmt).all())

@router.get("/readings/{reading_id}", response_model=TelemetryReadingRead)
def get_reading(reading_id: int, db: Session = Depends(get_db)) -> TelemetryReading:
    reading = db.get(TelemetryReading, reading_id)
    if reading is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Telemetry reading not found")
    return reading
