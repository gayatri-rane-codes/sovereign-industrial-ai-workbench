"""Pure database simulation runner: ticks all machines, persists readings, prunes history, and manages alerts."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.telemetry import (
    Alert,
    AlertSeverity,
    AlertState,
    Machine,
    SimulatorState,
    TelemetryReading,
)
from app.simulator import ASSETS, SENSORS, generate_reading
from app.simulator.status import SensorHealthStatus, classify_reading_status


def _severity_from_status(status: SensorHealthStatus) -> AlertSeverity | None:
    if status == SensorHealthStatus.CRITICAL:
        return AlertSeverity.CRITICAL
    if status == SensorHealthStatus.WARNING:
        return AlertSeverity.WARNING
    return None


def _active_threshold_for_status(sensor: str, machine_id: str, status: SensorHealthStatus) -> float:
    thresholds = ASSETS[machine_id].sensors[sensor]
    if status == SensorHealthStatus.CRITICAL:
        return thresholds.critical_threshold
    if status == SensorHealthStatus.WARNING:
        return thresholds.warning_threshold
    return thresholds.warning_threshold


def _prune_machine_history(db: Session, machine_id: str, keep_newest: int) -> None:
    if keep_newest < 1:
        keep_newest = 1
    ids_to_keep = list(
        db.execute(
            select(TelemetryReading.id)
            .where(TelemetryReading.machine_id == machine_id)
            .order_by(TelemetryReading.tick.desc(), TelemetryReading.id.desc())
            .limit(keep_newest)
        )
        .scalars()
        .all()
    )
    if not ids_to_keep:
        return
    db.execute(
        db.flush()
        delete(TelemetryReading).where(
            TelemetryReading.machine_id == machine_id,
            TelemetryReading.id.notin_(ids_to_keep),
        )
    )


def _update_alerts_for_machine(
    db: Session,
    machine_id: str,
    tick: int,
    timestamp: datetime,
    sensor_values: dict[str, float],
    sensor_statuses: dict[str, SensorHealthStatus],
    counters: dict[str, int],
) -> None:
    active_alerts = {
        alert.sensor: alert
        for alert in db.execute(
            select(Alert).where(
                Alert.machine_id == machine_id,
                Alert.state == AlertState.ACTIVE,
            )
        )
        .scalars()
        .all()
    }

    for sensor in SENSORS:
        status = sensor_statuses[sensor]
        value = sensor_values[sensor]
        desired_sev = _severity_from_status(status)
        existing = active_alerts.get(sensor)

        if desired_sev is None:
            if existing is not None:
                existing.state = AlertState.CLEARED
                existing.cleared_at = timestamp
                counters["cleared"] += 1
            continue

        threshold_val = _active_threshold_for_status(sensor, machine_id, status)
        if existing is None:
            db.add(
                Alert(
                    machine_id=machine_id,
                    sensor=sensor,
                    severity=desired_sev,
                    state=AlertState.ACTIVE,
                    opened_tick=tick,
                    opened_at=timestamp,
                    cleared_at=None,
                    peak_value=value,
                    threshold=threshold_val,
                )
            )
            counters["opened"] += 1
        else:
            existing.peak_value = max(existing.peak_value, value)
            if desired_sev != existing.severity:
                existing.severity = desired_sev
                existing.threshold = threshold_val
                counters["escalated"] += 1


def advance(
    db: Session,
    n_ticks: int,
    *,
    seed: str | None = None,
    retention_limit: int | None = None,
) -> dict[str, int]:
    """Advance the simulation clock by n_ticks and persist readings and alert transitions."""
    if not isinstance(n_ticks, int) or isinstance(n_ticks, bool) or n_ticks < 1:
        raise ValueError(f"n_ticks must be a positive integer, got {n_ticks!r}")

    sim_seed = seed if seed is not None else settings.SIMULATOR_SEED
    keep_n = retention_limit if retention_limit is not None else settings.TELEMETRY_RETENTION_PER_MACHINE

    state = db.execute(select(SimulatorState).where(SimulatorState.id == 1)).scalar_one_or_none()
    if state is None:
        state = SimulatorState(id=1, global_tick=0)
        db.add(state)
        db.flush()

    machines = list(db.execute(select(Machine).order_by(Machine.machine_id.asc())).scalars().all())
    base_time = datetime(2026, 12, 9, 0, 0, 0, tzinfo=timezone.utc)

    counters = {
        "advanced_ticks": n_ticks,
        "readings_persisted": 0,
        "opened": 0,
        "escalated": 0,
        "cleared": 0,
    }

    for _ in range(n_ticks):
        next_tick = state.global_tick + 1
        reading_ts = base_time + timedelta(seconds=next_tick * 5)

        for machine in machines:
            existing_reading = db.execute(
                select(TelemetryReading.id).where(
                    TelemetryReading.machine_id == machine.machine_id,
                    TelemetryReading.tick == next_tick,
                )
            ).scalar_one_or_none()

            sim_readings = [
                generate_reading(
                    machine_id=machine.machine_id,
                    scenario=machine.current_scenario,
                    tick=next_tick,
                    scenario_start_tick=machine.scenario_start_tick,
                    seed=sim_seed,
                    sensor=sensor_name,
                )
                for sensor_name in SENSORS
            ]
            report = classify_reading_status(sim_readings)
            values_by_sensor = {r.sensor: r.value for r in sim_readings}
            statuses_map = {k: v.value for k, v in report.sensor_statuses.items()}

            if existing_reading is None:
                db.add(
                    TelemetryReading(
                        machine_id=machine.machine_id,
                        tick=next_tick,
                        timestamp=reading_ts,
                        temperature=values_by_sensor["temperature"],
                        vibration=values_by_sensor["vibration"],
                        pressure=values_by_sensor["pressure"],
                        rpm=values_by_sensor["rpm"],
                        motor_current=values_by_sensor["motor_current"],
                        overall_status=report.overall_status,
                        sensor_statuses=statuses_map,
                    )
                )
                counters["readings_persisted"] += 1

            _update_alerts_for_machine(
                db=db,
                machine_id=machine.machine_id,
                tick=next_tick,
                timestamp=reading_ts,
                sensor_values=values_by_sensor,
                sensor_statuses=report.sensor_statuses,
                counters=counters,
            )
            _prune_machine_history(db=db, machine_id=machine.machine_id, keep_newest=keep_n)

        state.global_tick = next_tick

    counters["global_tick"] = state.global_tick
    return counters

