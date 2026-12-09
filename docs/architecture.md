# Architecture

## Overview

The Sovereign Industrial AI Workbench is structured as a FastAPI backend, PostgreSQL (with `pgvector` and append-only audit triggers), and local Ollama inference.

## Data Model and Persistence

- `machines`: Stores registered assets (`CNC-001`, `CNC-002`, `PRESS-001`, `PUMP-001`, `MOTOR-001`), machine metadata, `current_scenario`, `scenario_start_tick`, and `created_at`.
- `simulator_state`: Single-row state (`id = 1`) holding `global_tick`.
- `telemetry_readings`: Stores per-tick readings per machine (`temperature`, `vibration`, `pressure`, `rpm`, `motor_current`, `overall_status`, `sensor_statuses` JSONB) with unique `(machine_id, tick)` and index `(machine_id, tick DESC)`. Retention prunes older readings per machine to `TELEMETRY_RETENTION_PER_MACHINE` (default `5000`).
- `alerts`: Tracks `WARNING` and `CRITICAL` alerts in `ACTIVE` or `CLEARED` state (`opened_tick`, `opened_at`, `cleared_at`, `peak_value`, `threshold`), enforcing at most one `ACTIVE` alert per `(machine_id, sensor)` and updating severity/peak in place when escalated.
- `user_machine_access`: Maps users to assigned `machine_id` values with a unique `(user_id, machine_id)` pair.

## Access Control and Machine Scoping

- Authentication issues HS256 JWT tokens and enforces roles `ADMIN > ENGINEER > VIEWER` via `require_role`.
- `ADMIN` can access all machines.
- `ENGINEER` and `VIEWER` are restricted to machines in `user_machine_access`. Requesting an unassigned machine returns `403` and logs an `ACCESS_DENIED` entry in `audit_logs`; unknown machine IDs return `404`.
- `POST /api/v1/simulator/tick` (`n` between `1` and `100`) is restricted to `ENGINEER` and `ADMIN` and writes an audit entry.
