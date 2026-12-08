"""Deterministic unit tests for the industrial telemetry simulator."""

from datetime import datetime, timezone
import pytest

from app.simulator import (
    ASSETS,
    ScenarioMode,
    TelemetryEngine,
    get_simulator_status,
)


def test_simulator_status_metadata() -> None:
    status = get_simulator_status()
    assert status.deterministic is True
    assert status.asset_count == len(ASSETS)
    assert status.assets == sorted(ASSETS.keys())
    assert status.scenarios == ["NORMAL", "ELEVATED", "DEGRADED", "CRITICAL"]


def test_identical_inputs_produce_identical_outputs() -> None:
    base = datetime(2026, 12, 8, 12, 0, 0, tzinfo=timezone.utc)
    engine_a = TelemetryEngine(seed="seed-alpha", step_seconds=10, base_time=base)
    engine_b = TelemetryEngine(seed="seed-alpha", step_seconds=10, base_time=base)

    fleet_a = engine_a.generate_fleet_telemetry(step=7, scenario=ScenarioMode.DEGRADED)
    fleet_b = engine_b.generate_fleet_telemetry(step=7, scenario=ScenarioMode.DEGRADED)

    assert fleet_a == fleet_b


def test_different_seeds_produce_different_values() -> None:
    engine_1 = TelemetryEngine(seed="seed-one")
    engine_2 = TelemetryEngine(seed="seed-two")

    pts_1 = engine_1.generate_asset_telemetry("TURB-01", step=3, scenario=ScenarioMode.NORMAL)
    pts_2 = engine_2.generate_asset_telemetry("TURB-01", step=3, scenario=ScenarioMode.NORMAL)

    assert [p.value for p in pts_1] != [p.value for p in pts_2]


def test_critical_scenario_increases_bias_and_anomalies() -> None:
    engine = TelemetryEngine(seed="critical-check")
    normal_pts = engine.generate_fleet_telemetry(step=4, scenario=ScenarioMode.NORMAL)
    critical_pts = engine.generate_fleet_telemetry(step=4, scenario=ScenarioMode.CRITICAL)

    normal_anom_count = sum(1 for pts in normal_pts.values() for p in pts if p.is_anomalous)
    critical_anom_count = sum(1 for pts in critical_pts.values() for p in pts if p.is_anomalous)

    assert normal_anom_count == 0
    assert critical_anom_count > 0


def test_unknown_asset_and_negative_step_raise() -> None:
    engine = TelemetryEngine()
    with pytest.raises(KeyError):
        engine.generate_asset_telemetry("UNKNOWN-99", step=0)
    with pytest.raises(ValueError):
        engine.generate_asset_telemetry("TURB-01", step=-1)
