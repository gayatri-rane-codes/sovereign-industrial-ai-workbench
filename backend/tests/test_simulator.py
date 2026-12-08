"""Tests for the deterministic industrial telemetry simulator."""

import math
import pytest

from app.simulator import (
    ASSETS,
    SCENARIOS,
    SENSORS,
    ScenarioMode,
    SensorHealthStatus,
    classify_reading_status,
    generate_reading,
)

EXPECTED_MACHINES = ("CNC-001", "CNC-002", "PRESS-001", "PUMP-001", "MOTOR-001")
EXPECTED_SCENARIOS = (
    ScenarioMode.NORMAL,
    ScenarioMode.OVERHEATING,
    ScenarioMode.HIGH_VIBRATION,
    ScenarioMode.LOW_PRESSURE,
    ScenarioMode.MOTOR_OVERCURRENT,
    ScenarioMode.COMBINED_OVERHEATING_VIBRATION,
)


def test_determinism_and_call_order_independence() -> None:
    calls = [
        ("MOTOR-001", ScenarioMode.COMBINED_OVERHEATING_VIBRATION, 18, 5, "order-seed", "vibration"),
        ("CNC-001", ScenarioMode.OVERHEATING, 12, 2, "order-seed", "temperature"),
        ("PRESS-001", ScenarioMode.LOW_PRESSURE, 25, 5, "order-seed", "pressure"),
        ("PUMP-001", ScenarioMode.MOTOR_OVERCURRENT, 15, 0, "order-seed", "motor_current"),
    ]
    forward = [
        generate_reading(m, sc, t, start, s, sen) for (m, sc, t, start, s, sen) in calls
    ]
    reverse = [
        generate_reading(m, sc, t, start, s, sen) for (m, sc, t, start, s, sen) in reversed(calls)
    ]
    assert forward == list(reversed(reverse))


def test_normal_1000_ticks_all_assets_within_band_and_normal_status() -> None:
    assert tuple(ASSETS.keys()) == EXPECTED_MACHINES
    for machine_id, spec in ASSETS.items():
        for tick in range(1000):
            readings = [
                generate_reading(
                    machine_id=machine_id,
                    scenario=ScenarioMode.NORMAL,
                    tick=tick,
                    scenario_start_tick=0,
                    seed="normal-1000-seed",
                    sensor=sensor_name,
                )
                for sensor_name in SENSORS
            ]
            report = classify_reading_status(readings)
            assert report.overall_status == SensorHealthStatus.NORMAL
            for reading in readings:
                th = spec.sensors[reading.sensor]
                assert abs(reading.value - th.nominal) <= th.normal_band + 1e-6
                assert report.sensor_statuses[reading.sensor] == SensorHealthStatus.NORMAL


@pytest.mark.parametrize(
    ("scenario", "target_sensor", "unaffected_sensors"),
    [
        (ScenarioMode.OVERHEATING, "temperature", ("vibration", "pressure", "rpm")),
        (ScenarioMode.HIGH_VIBRATION, "vibration", ("temperature", "pressure", "rpm", "motor_current")),
        (ScenarioMode.LOW_PRESSURE, "pressure", ("temperature", "vibration", "rpm", "motor_current")),
        (ScenarioMode.MOTOR_OVERCURRENT, "motor_current", ("temperature", "vibration", "pressure")),
        (ScenarioMode.COMBINED_OVERHEATING_VIBRATION, "temperature", ("pressure", "rpm", "motor_current")),
    ],
)
def test_fault_scenarios_start_tick_warning_critical_and_unaffected(
    scenario: ScenarioMode,
    target_sensor: str,
    unaffected_sensors: tuple[str, ...],
) -> None:
    machine_id = "CNC-001"
    start_tick = 10
    statuses_by_tick: list[SensorHealthStatus] = []

    for tick in range(0, 31):
        readings = [
            generate_reading(
                machine_id=machine_id,
                scenario=scenario,
                tick=tick,
                scenario_start_tick=start_tick,
                seed="ramp-check-seed",
                sensor=s,
            )
            for s in SENSORS
        ]
        by_sensor = {r.sensor: r for r in readings}
        if tick < start_tick:
            assert by_sensor[target_sensor].fault_active is False
            assert abs(by_sensor[target_sensor].value - by_sensor[target_sensor].nominal) <= (
                ASSETS[machine_id].sensors[target_sensor].normal_band + 1e-6
            )

        report = classify_reading_status(readings)
        statuses_by_tick.append(report.sensor_statuses[target_sensor])

        for u_sensor in unaffected_sensors:
            assert report.sensor_statuses[u_sensor] == SensorHealthStatus.NORMAL

    assert SensorHealthStatus.WARNING in statuses_by_tick
    assert SensorHealthStatus.CRITICAL in statuses_by_tick
    assert statuses_by_tick.index(SensorHealthStatus.WARNING) < statuses_by_tick.index(
        SensorHealthStatus.CRITICAL
    )


def test_combined_affects_only_temperature_and_vibration() -> None:
    machine_id = "MOTOR-001"
    start_tick = 5
    for tick in range(start_tick, start_tick + SCENARIOS[ScenarioMode.COMBINED_OVERHEATING_VIBRATION].ramp_ticks + 1):
        readings = [
            generate_reading(
                machine_id=machine_id,
                scenario=ScenarioMode.COMBINED_OVERHEATING_VIBRATION,
                tick=tick,
                scenario_start_tick=start_tick,
                seed="combined-check-seed",
                sensor=s,
            )
            for s in SENSORS
        ]
        for r in readings:
            if r.sensor in ("temperature", "vibration"):
                assert r.fault_active is True
            else:
                assert r.fault_active is False


def test_all_5_assets_x_6_scenarios_valid_numbers() -> None:
    assert tuple(ScenarioMode) == EXPECTED_SCENARIOS
    for machine_id, spec in ASSETS.items():
        for scenario in ScenarioMode:
            for tick in (0, 5, 25):
                for sensor in SENSORS:
                    reading = generate_reading(
                        machine_id=machine_id,
                        scenario=scenario,
                        tick=tick,
                        scenario_start_tick=5,
                        seed="matrix-valid-seed",
                        sensor=sensor,
                    )
                    th = spec.sensors[sensor]
                    assert not math.isnan(reading.value)
                    assert not math.isinf(reading.value)
                    assert th.min_physical <= reading.value <= th.max_physical


def test_seed_isolation_and_invalid_inputs() -> None:
    r_a = generate_reading("CNC-001", ScenarioMode.OVERHEATING, tick=15, scenario_start_tick=5, seed="seed-x", sensor="temperature")
    r_b = generate_reading("CNC-001", ScenarioMode.OVERHEATING, tick=15, scenario_start_tick=5, seed="seed-y", sensor="temperature")
    assert r_a.value != r_b.value

    with pytest.raises(KeyError):
        generate_reading("INVALID-999", ScenarioMode.NORMAL, tick=0, scenario_start_tick=0, seed="seed-x")

    with pytest.raises(ValueError):
        generate_reading("CNC-001", "NOT_A_SCENARIO", tick=0, scenario_start_tick=0, seed="seed-x")
