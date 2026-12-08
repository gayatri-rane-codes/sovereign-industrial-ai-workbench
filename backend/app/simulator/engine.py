"""Pure-function deterministic industrial telemetry engine."""

from enum import Enum
import hashlib
import math
from pydantic import BaseModel, ConfigDict, Field

from app.simulator.assets import ASSETS, AssetSpec, SENSORS, SensorThresholds
from app.simulator.scenarios import SCENARIOS, ScenarioMode


class RampShape(str, Enum):
    """Shape of a deterministic scenario fault ramp over ticks."""

    NONE = "none"
    QUADRATIC_EASE_IN = "quadratic_ease_in"
    LINEAR = "linear"
    QUADRATIC_DROP = "quadratic_drop"
    DUAL_RAMP = "dual_ramp"


class ScenarioSignature(BaseModel):
    """Documentation metadata describing a scenario signature."""

    model_config = ConfigDict(frozen=True)

    scenario: ScenarioMode
    affected_sensors: list[str]
    ramp_shape: RampShape
    ramp_ticks: int
    final_multiple_of_nominal: dict[str, float]
    notes: str


SCENARIO_SIGNATURES: dict[ScenarioMode, ScenarioSignature] = {
    ScenarioMode.NORMAL: ScenarioSignature(
        scenario=ScenarioMode.NORMAL,
        affected_sensors=[],
        ramp_shape=RampShape.NONE,
        ramp_ticks=20,
        final_multiple_of_nominal={s: 1.0 for s in SENSORS},
        notes="All sensors remain near nominal within normal_band.",
    ),
    ScenarioMode.OVERHEATING: ScenarioSignature(
        scenario=ScenarioMode.OVERHEATING,
        affected_sensors=["temperature", "motor_current"],
        ramp_shape=RampShape.QUADRATIC_EASE_IN,
        ramp_ticks=20,
        final_multiple_of_nominal={"temperature": 1.75, "motor_current": 1.12},
        notes="temperature ramps quadratically to 1.75x nominal; motor_current rises slightly to 1.12x nominal.",
    ),
    ScenarioMode.HIGH_VIBRATION: ScenarioSignature(
        scenario=ScenarioMode.HIGH_VIBRATION,
        affected_sensors=["vibration"],
        ramp_shape=RampShape.LINEAR,
        ramp_ticks=20,
        final_multiple_of_nominal={"vibration": 3.20},
        notes="vibration ramps linearly to 3.20x nominal.",
    ),
    ScenarioMode.LOW_PRESSURE: ScenarioSignature(
        scenario=ScenarioMode.LOW_PRESSURE,
        affected_sensors=["pressure"],
        ramp_shape=RampShape.QUADRATIC_DROP,
        ramp_ticks=20,
        final_multiple_of_nominal={"pressure": 0.35},
        notes="pressure ramps down quadratically to 0.35x nominal.",
    ),
    ScenarioMode.MOTOR_OVERCURRENT: ScenarioSignature(
        scenario=ScenarioMode.MOTOR_OVERCURRENT,
        affected_sensors=["motor_current", "rpm"],
        ramp_shape=RampShape.LINEAR,
        ramp_ticks=20,
        final_multiple_of_nominal={"motor_current": 1.80, "rpm": 0.94},
        notes="motor_current ramps linearly to 1.80x nominal; rpm dips slightly to 0.94x nominal.",
    ),
    ScenarioMode.COMBINED_OVERHEATING_VIBRATION: ScenarioSignature(
        scenario=ScenarioMode.COMBINED_OVERHEATING_VIBRATION,
        affected_sensors=["temperature", "vibration"],
        ramp_shape=RampShape.DUAL_RAMP,
        ramp_ticks=20,
        final_multiple_of_nominal={"temperature": 1.75, "vibration": 3.20},
        notes="temperature ramps quadratically to 1.75x nominal and vibration ramps linearly to 3.20x nominal.",
    ),
}


class TelemetryReading(BaseModel):
    """Pydantic v2 reading model for a single sensor on a machine at a tick."""

    model_config = ConfigDict(frozen=True)

    machine_id: str
    machine_type: str
    sensor: str
    scenario: ScenarioMode
    tick: int = Field(ge=0)
    scenario_start_tick: int = Field(ge=0)
    seed: str
    value: float
    unit: str
    nominal: float
    warning_threshold: float
    critical_threshold: float
    fault_active: bool


def _rng_unit_signed(seed: str, machine_id: str, sensor: str, tick: int) -> float:
    """Deterministic float in [-1.0, 1.0] from SHA-256 over (seed, machine_id, sensor, tick)."""
    payload = f"{seed}|{machine_id}|{sensor}|{tick}".encode("utf-8")
    digest = hashlib.sha256(payload).digest()
    raw_int = int.from_bytes(digest[:8], byteorder="big", signed=False)
    unit = raw_int / float((1 << 64) - 1)
    return (unit * 2.0) - 1.0


def _ramp_progress(tick: int, scenario_start_tick: int, ramp_ticks: int) -> float:
    """Normalized progress in [0.0, 1.0] once tick >= scenario_start_tick."""
    if tick < scenario_start_tick:
        return 0.0
    elapsed = tick - scenario_start_tick
    if ramp_ticks <= 0:
        return 1.0
    return min(max(elapsed / float(ramp_ticks), 0.0), 1.0)


def _target_mean(
    sensor: str,
    thresholds: SensorThresholds,
    scenario: ScenarioMode,
    tick: int,
    scenario_start_tick: int,
) -> tuple[float, bool]:
    """Compute target mean value and whether the fault ramp is active for this sensor."""
    spec = SCENARIOS[scenario]
    if scenario == ScenarioMode.NORMAL or tick < scenario_start_tick:
        return thresholds.nominal, False

    p = _ramp_progress(tick, scenario_start_tick, spec.ramp_ticks)
    if scenario == ScenarioMode.OVERHEATING:
        if sensor == "temperature":
            factor = 1.0 + ((spec.primary_final_multiple - 1.0) * (p * p))
            return thresholds.nominal * factor, True
        if sensor == "motor_current":
            factor = 1.0 + ((spec.secondary_final_multiple - 1.0) * p)
            return thresholds.nominal * factor, True
        return thresholds.nominal, False

    if scenario == ScenarioMode.HIGH_VIBRATION:
        if sensor == "vibration":
            factor = 1.0 + ((spec.primary_final_multiple - 1.0) * p)
            return thresholds.nominal * factor, True
        return thresholds.nominal, False

    if scenario == ScenarioMode.LOW_PRESSURE:
        if sensor == "pressure":
            factor = 1.0 + ((spec.primary_final_multiple - 1.0) * (p * p))
            return thresholds.nominal * factor, True
        return thresholds.nominal, False

    if scenario == ScenarioMode.MOTOR_OVERCURRENT:
        if sensor == "motor_current":
            factor = 1.0 + ((spec.primary_final_multiple - 1.0) * p)
            return thresholds.nominal * factor, True
        if sensor == "rpm":
            factor = 1.0 + ((spec.secondary_final_multiple - 1.0) * p)
            return thresholds.nominal * factor, True
        return thresholds.nominal, False

    if scenario == ScenarioMode.COMBINED_OVERHEATING_VIBRATION:
        if sensor == "temperature":
            factor = 1.0 + ((spec.primary_final_multiple - 1.0) * (p * p))
            return thresholds.nominal * factor, True
        if sensor == "vibration":
            factor = 1.0 + ((spec.secondary_final_multiple - 1.0) * p)
            return thresholds.nominal * factor, True
        return thresholds.nominal, False

    return thresholds.nominal, False


def generate_reading(
    machine_id: str,
    scenario: ScenarioMode | str,
    tick: int,
    scenario_start_tick: int = 0,
    seed: str = "workbench-sim-v1",
    sensor: str = "temperature",
) -> TelemetryReading:
    """Pure function generating a deterministic Pydantic v2 telemetry reading."""
    if not isinstance(tick, int) or isinstance(tick, bool) or tick < 0:
        raise ValueError(f"tick must be a non-negative integer, got {tick!r}")
    if not isinstance(scenario_start_tick, int) or isinstance(scenario_start_tick, bool) or scenario_start_tick < 0:
        raise ValueError(
            f"scenario_start_tick must be a non-negative integer, got {scenario_start_tick!r}"
        )

    asset: AssetSpec | None = ASSETS.get(machine_id)
    if asset is None:
        raise KeyError(f"Unknown machine_id {machine_id!r}. Valid machines: {sorted(ASSETS.keys())}")

    try:
        scenario_mode = scenario if isinstance(scenario, ScenarioMode) else ScenarioMode(scenario)
    except ValueError as exc:
        valid_modes = [m.value for m in ScenarioMode]
        raise ValueError(f"Unknown scenario {scenario!r}. Valid scenarios: {valid_modes}") from exc

    if sensor not in asset.sensors:
        raise KeyError(f"Unknown sensor {sensor!r} for machine {machine_id!r}. Valid sensors: {list(SENSORS)}")

    thresholds = asset.sensors[sensor]
    mean_val, fault_active = _target_mean(
        sensor=sensor,
        thresholds=thresholds,
        scenario=scenario_mode,
        tick=tick,
        scenario_start_tick=scenario_start_tick,
    )
    signed_unit = _rng_unit_signed(seed=seed, machine_id=machine_id, sensor=sensor, tick=tick)
    noise = signed_unit * thresholds.normal_band
    clamped = min(max(mean_val + noise, thresholds.min_physical), thresholds.max_physical)
    if math.isnan(clamped) or math.isinf(clamped):
        raise ValueError("Computed telemetry value is non-finite")

    return TelemetryReading(
        machine_id=asset.machine_id,
        machine_type=asset.machine_type,
        sensor=sensor,
        scenario=scenario_mode,
        tick=tick,
        scenario_start_tick=scenario_start_tick,
        seed=seed,
        value=round(clamped, 6),
        unit=thresholds.unit,
        nominal=thresholds.nominal,
        warning_threshold=thresholds.warning_threshold,
        critical_threshold=thresholds.critical_threshold,
        fault_active=fault_active,
    )
