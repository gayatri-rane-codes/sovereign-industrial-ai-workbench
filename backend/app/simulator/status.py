"""Threshold classification and overall machine status from telemetry readings."""

from enum import Enum
from pydantic import BaseModel, ConfigDict

from app.simulator.assets import ASSETS, SensorThresholds
from app.simulator.engine import TelemetryReading


class SensorHealthStatus(str, Enum):
    """Health classification for a sensor or overall machine state."""

    NORMAL = "NORMAL"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


_STATUS_SEVERITY: dict[SensorHealthStatus, int] = {
    SensorHealthStatus.NORMAL: 0,
    SensorHealthStatus.WARNING: 1,
    SensorHealthStatus.CRITICAL: 2,
}


class TelemetryStatusReport(BaseModel):
    """Per-sensor and overall worst-case status report."""

    model_config = ConfigDict(frozen=True)

    machine_id: str
    tick: int
    overall_status: SensorHealthStatus
    sensor_statuses: dict[str, SensorHealthStatus]


def classify_sensor_value(value: float, thresholds: SensorThresholds) -> SensorHealthStatus:
    """Classify a single sensor value against WARNING and CRITICAL thresholds."""
    if thresholds.higher_is_worse:
        if value >= thresholds.critical_threshold:
            return SensorHealthStatus.CRITICAL
        if value >= thresholds.warning_threshold:
            return SensorHealthStatus.WARNING
        return SensorHealthStatus.NORMAL

    if value <= thresholds.critical_threshold:
        return SensorHealthStatus.CRITICAL
    if value <= thresholds.warning_threshold:
        return SensorHealthStatus.WARNING
    return SensorHealthStatus.NORMAL


def classify_reading_status(readings: list[TelemetryReading]) -> TelemetryStatusReport:
    """Classify each sensor reading and compute overall worst-case status."""
    if not readings:
        raise ValueError("readings must not be empty")

    machine_id = readings[0].machine_id
    tick = readings[0].tick
    asset = ASSETS.get(machine_id)
    if asset is None:
        raise KeyError(f"Unknown machine_id {machine_id!r}")

    sensor_statuses: dict[str, SensorHealthStatus] = {}
    worst_status = SensorHealthStatus.NORMAL

    for reading in readings:
        if reading.machine_id != machine_id:
            raise ValueError(
                f"Mixed machine_id in readings batch: expected {machine_id!r}, got {reading.machine_id!r}"
            )
        thresholds = asset.sensors.get(reading.sensor)
        if thresholds is None:
            raise KeyError(f"Unknown sensor {reading.sensor!r} for machine {machine_id!r}")
        state = classify_sensor_value(reading.value, thresholds)
        sensor_statuses[reading.sensor] = state
        if _STATUS_SEVERITY[state] > _STATUS_SEVERITY[worst_status]:
            worst_status = state

    return TelemetryStatusReport(
        machine_id=machine_id,
        tick=tick,
        overall_status=worst_status,
        sensor_statuses=sensor_statuses,
    )
