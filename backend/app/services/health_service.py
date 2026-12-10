"""Pure, deterministic machine health scoring and explainable factor reporting."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.telemetry import Alert, AlertSeverity, AlertState, TelemetryReading
from app.simulator import SENSORS
from app.simulator.status import SensorHealthStatus


def _compute_sensor_slopes(readings_asc: list[TelemetryReading], sensor: str) -> float:
    n = len(readings_asc)
    if n < 2:
        return 0.0
    xs = [float(r.tick) for r in readings_asc]
    ys = [float(getattr(r, sensor)) for r in readings_asc]
    x_mean = sum(xs) / n
    y_mean = sum(ys) / n
    denom = sum((x - x_mean) ** 2 for x in xs)
    if denom == 0.0:
        return 0.0
    return sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys)) / denom


def compute_machine_health(
    db: Session,
    machine_id: str,
    *,
    window_ticks: int | None = None,
) -> dict:
    n_window = window_ticks if window_ticks is not None else getattr(settings, "HEALTH_TREND_WINDOW_TICKS", 5)
    if n_window < 2:
        n_window = 2
    recent_desc = list(
        db.execute(
            select(TelemetryReading)
            .where(TelemetryReading.machine_id == machine_id)
            .order_by(TelemetryReading.tick.desc(), TelemetryReading.id.desc())
            .limit(n_window)
        )
        .scalars()
        .all()
    )
    readings_asc = list(reversed(recent_desc))
    latest = recent_desc[0] if recent_desc else None
    active_alerts = list(
        db.execute(
            select(Alert).where(
                Alert.machine_id == machine_id,
                Alert.state == AlertState.ACTIVE,
            )
        )
        .scalars()
        .all()
    )
    score = 100.0
    factors: list[str] = []
    latest_status = latest.overall_status if latest is not None else SensorHealthStatus.NORMAL
    latest_val = latest_status.value if hasattr(latest_status, "value") else str(latest_status)
    if latest_val == SensorHealthStatus.CRITICAL.value:
        score -= 25.0
        factors.append("overall status: CRITICAL (-25 pts)")
    elif latest_val == SensorHealthStatus.WARNING.value:
        score -= 10.0
        factors.append("overall status: WARNING (-10 pts)")
    else:
        factors.append("overall status: NORMAL (0 pts)")
    for alert in sorted(active_alerts, key=lambda a: a.sensor):
        sev_val = alert.severity.value if hasattr(alert.severity, "value") else str(alert.severity)
        if sev_val == AlertSeverity.CRITICAL.value:
            score -= 15.0
            factors.append(f"{alert.sensor}: active CRITICAL alert (-15 pts)")
        else:
            score -= 7.5
            factors.append(f"{alert.sensor}: active WARNING alert (-7.5 pts)")
    for sensor in SENSORS:
        slope = _compute_sensor_slopes(readings_asc, sensor)
        if abs(slope) >= 0.05:
            penalty = min(10.0, abs(slope) * 2.0)
            score -= penalty
            direction = "rising" if slope > 0 else "falling"
            factors.append(f"{sensor}: {direction} {abs(slope):.2f} per tick (-{penalty:.1f} pts)")
    clamped = int(round(max(0.0, min(100.0, score))))
    has_crit = any(
        (a.severity.value if hasattr(a.severity, "value") else str(a.severity)) == AlertSeverity.CRITICAL.value
        for a in active_alerts
    )
    status = "HEALTHY" if (clamped >= 80 and not has_crit) else ("DEGRADED" if clamped >= 45 else "CRITICAL")
    return {
        "machine_id": machine_id,
        "health_score": clamped,
        "health_status": status,
        "latest_tick": latest.tick if latest is not None else None,
        "active_alert_count": len(active_alerts),
        "factors": factors,
    }
