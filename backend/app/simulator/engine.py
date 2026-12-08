"""Pure-Python hash-based deterministic telemetry engine."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import math

from app.simulator.assets import ASSETS, AssetSpec, MetricEnvelope
from app.simulator.scenarios import SCENARIOS, ScenarioMode, ScenarioSpec


@dataclass(frozen=True)
class TelemetryPoint:
    """Single deterministic telemetry reading for an asset metric."""

    asset_id: str
    metric: str
    value: float
    unit: str
    scenario: ScenarioMode
    step: int
    timestamp: str
    seed: str
    is_anomalous: bool


def _unit_float_from_hash(parts: tuple[str, ...]) -> float:
    """Map arbitrary string parts deterministically into [0.0, 1.0)."""
    payload = "|".join(parts).encode("utf-8")
    digest = hashlib.sha256(payload).digest()
    integer = int.from_bytes(digest[:8], byteorder="big", signed=False)
    return integer / float(1 << 64)


class TelemetryEngine:
    """Stateless-friendly, reproducible industrial telemetry generator."""

    def __init__(
        self,
        seed: str = "workbench-sim-v1",
        step_seconds: int = 5,
        base_time: datetime | None = None,
    ) -> None:
        if step_seconds <= 0:
            raise ValueError("step_seconds must be positive")
        self.seed = seed
        self.step_seconds = step_seconds
        self.base_time = (
            base_time.astimezone(timezone.utc)
            if base_time is not None
            else datetime(2026, 12, 8, 0, 0, 0, tzinfo=timezone.utc)
        )

    def _compute_metric_value(
        self,
        asset_id: str,
        metric_name: str,
        envelope: MetricEnvelope,
        scenario_spec: ScenarioSpec,
        step: int,
    ) -> tuple[float, bool]:
        span = max(envelope.max_value - envelope.min_value, 1.0)
        u_phase = _unit_float_from_hash((self.seed, asset_id, metric_name, "phase"))
        u_noise = _unit_float_from_hash((self.seed, asset_id, metric_name, str(step), "noise"))
        u_anom = _unit_float_from_hash((self.seed, asset_id, metric_name, str(step), "anom"))

        phase = (2.0 * math.pi * u_phase) + (step * 0.22 * scenario_spec.drift_multiplier)
        wave = math.sin(phase) * (span * 0.08 * scenario_spec.drift_multiplier)
        centered_noise = ((u_noise * 2.0) - 1.0) * (span * scenario_spec.noise_amplitude_ratio)
        bias = span * scenario_spec.bias_shift_ratio

        is_anomalous = scenario_spec.anomaly_probability > 0.0 and u_anom < scenario_spec.anomaly_probability
        spike = 0.0
        if is_anomalous:
            direction = 1.0 if envelope.critical_high >= envelope.nominal else -1.0
            spike = direction * span * (0.25 + (0.20 * u_anom))

        raw_value = envelope.nominal + wave + centered_noise + bias + spike
        rounded_value = round(raw_value, 4)
        return rounded_value, is_anomalous

    def generate_asset_telemetry(
        self,
        asset_id: str,
        step: int = 0,
        scenario: ScenarioMode = ScenarioMode.NORMAL,
    ) -> list[TelemetryPoint]:
        """Generate deterministic points for every metric of a given asset at step."""
        if step < 0:
            raise ValueError("step must be non-negative")
        asset: AssetSpec | None = ASSETS.get(asset_id)
        if asset is None:
            raise KeyError(f"Unknown asset_id: {asset_id}")

        scenario_spec = SCENARIOS[scenario]
        ts = (self.base_time + timedelta(seconds=step * self.step_seconds)).isoformat()
        points: list[TelemetryPoint] = []

        for metric_name, envelope in asset.metrics.items():
            value, is_anomalous = self._compute_metric_value(
                asset_id=asset.asset_id,
                metric_name=metric_name,
                envelope=envelope,
                scenario_spec=scenario_spec,
                step=step,
            )
            points.append(
                TelemetryPoint(
                    asset_id=asset.asset_id,
                    metric=metric_name,
                    value=value,
                    unit=envelope.unit,
                    scenario=scenario,
                    step=step,
                    timestamp=ts,
                    seed=self.seed,
                    is_anomalous=is_anomalous,
                )
            )
        return points

    def generate_fleet_telemetry(
        self,
        step: int = 0,
        scenario: ScenarioMode = ScenarioMode.NORMAL,
    ) -> dict[str, list[TelemetryPoint]]:
        """Generate deterministic telemetry across all registered assets."""
        return {
            asset_id: self.generate_asset_telemetry(asset_id=asset_id, step=step, scenario=scenario)
            for asset_id in sorted(ASSETS.keys())
        }
