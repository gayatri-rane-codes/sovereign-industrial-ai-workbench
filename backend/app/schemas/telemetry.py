"""Pydantic v2 schemas for machines, telemetry readings, alerts, and simulator state."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.simulator.scenarios import ScenarioMode
from app.simulator.status import SensorHealthStatus


class MachineSummary(BaseModel):
    """Machine metadata paired with current health status."""

    model_config = ConfigDict(from_attributes=True)

    machine_id: str
    display_name: str
    machine_type: str
    department: str
    current_scenario: ScenarioMode
    scenario_start_tick: int
    current_status: SensorHealthStatus


class MachineDetail(MachineSummary):
    """Detailed machine record including creation timestamp and latest reading."""

    created_at: datetime
    latest_tick: int | None = None
    latest_timestamp: datetime | None = None


class TelemetryReadingItem(BaseModel):
    """Persisted telemetry reading for a machine at a tick."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    machine_id: str
    tick: int
    timestamp: datetime
    temperature: float
    vibration: float
    pressure: float
    rpm: float
    motor_current: float
    overall_status: SensorHealthStatus
    sensor_statuses: dict[str, SensorHealthStatus]


class TelemetryHistoryResponse(BaseModel):
    """Ordered history series for a single machine."""

    machine_id: str
    from_tick: int | None
    to_tick: int | None
    limit: int
    count: int
    items: list[TelemetryReadingItem]


class AlertItem(BaseModel):
    """Persisted alert record for a machine sensor."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    machine_id: str
    sensor: str
    severity: str
    state: str
    opened_tick: int
    opened_at: datetime
    cleared_at: datetime | None
    peak_value: float
    threshold: float


class SimulatorTickRequest(BaseModel):
    """Request to advance simulation ticks."""

    n: int = Field(default=1, ge=1, le=100)


class SimulatorStateResponse(BaseModel):
    """Current simulator global tick and autorun status."""

    global_tick: int
    autorun_enabled: bool


class SimulatorTickResponse(BaseModel):
    """Result after advancing simulation ticks."""

    advanced_ticks: int
    global_tick: int
    readings_persisted: int
    alerts_opened: int
    alerts_escalated: int
    alerts_cleared: int
