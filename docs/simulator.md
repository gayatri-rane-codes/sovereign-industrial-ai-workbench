# Industrial Telemetry Simulator

## Overview

The telemetry simulator (`backend/app/simulator/`) is a pure-Python, deterministic engine designed for repeatable local testing, agent tool evaluation, and scenario replay without external network dependencies or wall-clock randomness.

## Architecture

- `assets.py`: Defines immutable asset specifications (`TURB-01`, `PUMP-02`, `COMP-03`, `CHLR-04`) and nominal operating envelopes (`MetricEnvelope`).
- `scenarios.py`: Defines `ScenarioMode` (`NORMAL`, `ELEVATED`, `DEGRADED`, `CRITICAL`) and scaling parameters (`drift_multiplier`, `noise_amplitude_ratio`, `bias_shift_ratio`, `anomaly_probability`).
- `engine.py`: Implements `TelemetryEngine`, using SHA-256 hashes over `(seed, asset_id, metric_name, step, channel)` to map outputs deterministically into `[0.0, 1.0)`.
- `status.py`: Exposes `get_simulator_status()` and `SimulatorStatus` for inspecting registered assets and scenarios.

## Determinism Guarantees

1. Identical `seed`, `asset_id`, `metric`, `step`, and `scenario` inputs always produce identical `TelemetryPoint` values and `is_anomalous` flags.
2. Changing `seed` alters generated trajectories while preserving deterministic reproducibility for that new seed.
3. Advancing `step` advances simulated timestamps by `step * step_seconds` from `base_time` and progresses deterministic waveforms and drift.
