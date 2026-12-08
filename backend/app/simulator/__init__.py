"""Deterministic industrial telemetry simulator package."""

from app.simulator.assets import ASSETS, AssetSpec, SENSORS, SensorThresholds
from app.simulator.engine import (
    SCENARIO_SIGNATURES,
    ScenarioSignature,
    TelemetryReading,
    generate_reading,
)
from app.simulator.scenarios import SCENARIOS, ScenarioMode, ScenarioSpec
from app.simulator.status import (
    SensorHealthStatus,
    TelemetryStatusReport,
    classify_reading_status,
)

__all__ = [
    "ASSETS",
    "AssetSpec",
    "SCENARIOS",
    "SCENARIO_SIGNATURES",
    "SENSORS",
    "ScenarioMode",
    "ScenarioSignature",
    "ScenarioSpec",
    "SensorHealthStatus",
    "SensorThresholds",
    "TelemetryReading",
    "TelemetryStatusReport",
    "classify_reading_status",
    "generate_reading",
]
