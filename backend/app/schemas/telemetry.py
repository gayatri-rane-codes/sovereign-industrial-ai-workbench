"""Pydantic schemas for telemetry, alerts, fault injection, events, error logs, maintenance, and health."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from app.models.telemetry import AlertSeverity, AlertState, ErrorLogLevel, MachineEventType, MaintenanceWorkType
from app.simulator.scenarios import ScenarioMode
from app.simulator.status import SensorHealthStatus


class MachineItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    machine_id: str
    display_name: str
    machine_type: str
    department: str
    current_scenario: ScenarioMode
    scenario_start_tick: int
    created_at: datetime


class TelemetryReadingItem(BaseModel):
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
    sensor_statuses: dict[str, str]


class TelemetryHistoryResponse(BaseModel):
    machine_id: str
    from_tick: int | None
    to_tick: int | None
    limit: int
    count: int
    items: list[TelemetryReadingItem]


class AlertItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    machine_id: str
    sensor: str
    severity: AlertSeverity
    state: AlertState
    opened_tick: int
    opened_at: datetime
    cleared_at: datetime | None
    peak_value: float
    threshold: float


class ScenarioInjectRequest(BaseModel):
    scenario: ScenarioMode


class ScenarioActionResponse(BaseModel):
    machine_id: str
    current_scenario: ScenarioMode
    scenario_start_tick: int
    event_id: int
    event_type: MachineEventType


class MachineEventItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    machine_id: str
    tick: int
    timestamp: datetime
    event_type: MachineEventType
    details: dict
    actor: str


class ErrorLogItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    machine_id: str
    tick: int
    timestamp: datetime
    level: ErrorLogLevel
    code: str
    message: str
    source: str


class MaintenanceHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    machine_id: str
    performed_on: date
    work_type: MaintenanceWorkType
    technician: str
    description: str
    parts_replaced: str


class MachineHealthResponse(BaseModel):
    machine_id: str
    health_score: int
    health_status: str
    latest_tick: int | None
    active_alert_count: int
    factors: list[str]


class SimulatorStateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int = 1
    global_tick: int = 0


class SimulatorTickRequest(BaseModel):
    n: int = 1
    seed: str | None = None


class SimulatorTickResponse(BaseModel):
    advanced_ticks: int
    global_tick: int
    readings_persisted: int
    opened: int = 0
    escalated: int = 0
    cleared: int = 0
