"""Deterministic operating scenarios from NORMAL to CRITICAL."""

from dataclasses import dataclass
from enum import Enum


class ScenarioMode(str, Enum):
    """Supported telemetry operating modes."""

    NORMAL = "NORMAL"
    ELEVATED = "ELEVATED"
    DEGRADED = "DEGRADED"
    CRITICAL = "CRITICAL"


@dataclass(frozen=True)
class ScenarioSpec:
    """Parameters shaping deterministic telemetry per scenario mode."""

    mode: ScenarioMode
    drift_multiplier: float
    noise_amplitude_ratio: float
    bias_shift_ratio: float
    anomaly_probability: float


SCENARIOS: dict[ScenarioMode, ScenarioSpec] = {
    ScenarioMode.NORMAL: ScenarioSpec(
        mode=ScenarioMode.NORMAL,
        drift_multiplier=0.15,
        noise_amplitude_ratio=0.015,
        bias_shift_ratio=0.0,
        anomaly_probability=0.0,
    ),
    ScenarioMode.ELEVATED: ScenarioSpec(
        mode=ScenarioMode.ELEVATED,
        drift_multiplier=0.45,
        noise_amplitude_ratio=0.025,
        bias_shift_ratio=0.06,
        anomaly_probability=0.05,
    ),
    ScenarioMode.DEGRADED: ScenarioSpec(
        mode=ScenarioMode.DEGRADED,
        drift_multiplier=0.85,
        noise_amplitude_ratio=0.04,
        bias_shift_ratio=0.14,
        anomaly_probability=0.20,
    ),
    ScenarioMode.CRITICAL: ScenarioSpec(
        mode=ScenarioMode.CRITICAL,
        drift_multiplier=1.40,
        noise_amplitude_ratio=0.06,
        bias_shift_ratio=0.26,
        anomaly_probability=0.55,
    ),
}
