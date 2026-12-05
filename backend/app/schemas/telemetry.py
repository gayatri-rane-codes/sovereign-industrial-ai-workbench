from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class TelemetryReadingCreate(BaseModel):
    asset_id: str = Field(..., min_length=1, max_length=128)
    metric_name: str = Field(..., min_length=1, max_length=128)
    metric_value: float
    unit: str = Field(..., min_length=1, max_length=32)
    status: Literal["normal", "warning", "critical"] = "normal"
    notes: str | None = Field(default=None, max_length=2000)

class TelemetryReadingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    asset_id: str
    metric_name: str
    metric_value: float
    unit: str
    status: str
    notes: str | None
    recorded_at: datetime
