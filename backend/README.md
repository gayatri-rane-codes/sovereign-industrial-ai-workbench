# Sovereign Industrial AI Workbench Backend

## Phase 1, Day 5 — Fault Injection, Events, Error Logs, Maintenance & Health
- `POST /api/v1/machines/{machine_id}/scenario` and `POST /api/v1/machines/{machine_id}/scenario/reset` (`ENGINEER`/`ADMIN`, machine-scoped, audit logged).
- `GET /api/v1/machines/{machine_id}/events`, `GET /api/v1/machines/{machine_id}/error-logs` (`?level=`), and `GET /api/v1/machines/{machine_id}/maintenance` (paginated, max limit `500`).
- `GET /api/v1/machines/{machine_id}/health` computes deterministic `health_score` (`0..100`), `health_status` (`HEALTHY`, `DEGRADED`, `CRITICAL`), and explainable `factors` from latest overall status, active alerts, and recent sensor trend slopes.
- Run `python -m app.cli seed-maintenance` to seed deterministic maintenance records across machines.
