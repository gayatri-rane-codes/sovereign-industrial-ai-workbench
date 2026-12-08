"""Fixed scenario definitions for deterministic industrial telemetry simulation."""

from enum import Enum
from pydantic import BaseModel, ConfigDict


class ScenarioMode(str, Enum):
    """Supported telemetry scenarios."""

    NORMAL = "NORMAL"
    OVERHEATING = "OVERHEATING"
    HIGH_VIBRATION = "HIGH_VIBRATION"
    LOW_PRESSURE = "LOW_PRESSURE"
    MOTOR_OVERCURRENT = "MOTOR_OVERCURRENT"
    COMBINED_OVERHEATING_VIBRATION = "COMBINED_OVERHEATING_VIBRATION"


class ScenarioSpec(BaseModel):
    """Ramp parameters per scenario mode."""

    model_config = ConfigDict(frozen=True)

    mode: ScenarioMode
    ramp_ticks: int = 20
    primary_final_multiple: float = 1.0
    secondary_sensor: str | None = None
    secondary_final_multiple: float = 1.0


SCENARIOS: dict[ScenarioMode, ScenarioSpec] = {
    ScenarioMode.NORMAL: ScenarioSpec(
        mode=ScenarioMode.NORMAL,
        ramp_ticks=20,
        primary_final_multiple=1.0,
        secondary_sensor=None,
        secondary_final_multiple=1.0,
    ),
    ScenarioMode.OVERHEATING: ScenarioSpec(
        mode=ScenarioMode.OVERHEATING,
        ramp_ticks=20,
        primary_final_multiple=1.75,
        secondary_sensor="motor_current",
        secondary_final_multiple=1.12,
    ),
    ScenarioMode.HIGH_VIBRATION: ScenarioSpec(
        mode=ScenarioMode.HIGH_VIBRATION,
        ramp_ticks=20,
        primary_final_multiple=3.20,
        secondary_sensor=None,
        secondary_final_multiple=1.0,
    ),
    ScenarioMode.LOW_PRESSURE: ScenarioSpec(
        mode=ScenarioMode.LOW_PRESSURE,
        ramp_ticks=20,
        primary_final_multiple=0.35,
        secondary_sensor=None,
        secondary_final_multiple=1.0,
    ),
    ScenarioMode.MOTOR_OVERCURRENT: ScenarioSpec(
        mode=ScenarioMode.MOTOR_OVERCURRENT,
        ramp_ticks=20,
        primary_final_multiple=1.80,
        secondary_sensor="rpm",
        secondary_final_multiple=0.94,
    ),
    ScenarioMode.COMBINED_OVERHEATING_VIBRATION: ScenarioSpec(
        mode=ScenarioMode.COMBINED_OVERHEATING_VIBRATION,
        ramp_ticks=20,
        primary_final_multiple=1.75,
        secondary_sensor="vibration",
        secondary_final_multiple=3.20,
    ),
}
