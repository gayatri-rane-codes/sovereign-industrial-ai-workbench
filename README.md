# Sovereign Industrial AI Workbench

Monorepo foundation for the Sovereign Industrial AI Workbench with a FastAPI backend, PostgreSQL with pgvector, and local Ollama integration.

## Windows Setup

1. Install and start Docker Desktop.
2. Create and activate a Python 3.11 virtual environment (`.venv`) and install backend dependencies.
3. Install Ollama and pull required local models:
   - `ollama pull qwen2.5:3b`
   - `ollama pull nomic-embed-text`
4. Copy `.env.example` to `.env` and start the database container via Docker Compose.

## Run and Test Commands

- Start database: `docker compose -f infra\docker-compose.yml up -d`
- Run migrations: `Set-Location backend; .\.venv\Scripts\alembic.exe upgrade head`
- Seed users and machine access: `Set-Location backend; .\.venv\Scripts\python.exe -m app.cli seed-users`
- Run tests: `Set-Location backend; .\.venv\Scripts\pytest.exe -v`
- Run API: `Set-Location backend; .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000`

## Seeded Users and Machine Access

`python -m app.cli seed-users` seeds `ADMIN`, `ENGINEER`, and `VIEWER` accounts and assigns machines:
- `ADMIN`: Full access to all 5 assets (`CNC-001`, `CNC-002`, `PRESS-001`, `PUMP-001`, `MOTOR-001`).
- `ENGINEER`: Assigned all 5 assets (`CNC-001`, `CNC-002`, `PRESS-001`, `PUMP-001`, `MOTOR-001`).
- `VIEWER`: Assigned `CNC-001` and `PUMP-001` only.

## PowerShell API Examples (`Invoke-RestMethod`)

```powershell
$base = "[http://127.0.0.1:8000/api/v1](http://127.0.0.1:8000/api/v1)"
$login = Invoke-RestMethod -Method Post -Uri "$base/auth/login" -ContentType "application/json" -Body '{"username":"engineer","password":"<your-password>"}'
$headers = @{ Authorization = "Bearer $($login.access_token)" }

Invoke-RestMethod -Method Post -Uri "$base/simulator/tick" -Headers $headers -ContentType "application/json" -Body '{"n":5}'
Invoke-RestMethod -Method Get -Uri "$base/machines" -Headers $headers
Invoke-RestMethod -Method Get -Uri "$base/machines/CNC-001/telemetry/latest" -Headers $headers
Invoke-RestMethod -Method Get -Uri "$base/machines/CNC-001/telemetry/history?from_tick=1&to_tick=5&limit=200" -Headers $headers
Invoke-RestMethod -Method Get -Uri "$base/alerts?state=ACTIVE" -Headers $headers
```

## Authentication and Audit

- **Authentication**: Passwords use `argon2-cffi` with a minimum length of 12 characters. Login (`/api/v1/auth/login`) enforces per-username and per-IP rate limiting and issues HS256 JWT access tokens. Current user profile lookup is available at `GET /api/v1/auth/me`.
- **RBAC**: Roles follow `ADMIN > ENGINEER > VIEWER` enforced via `require_role(*roles)` and machine access via `require_machine_access(machine_id)`. Unauthorized access returns HTTP `403` and records an `ACCESS_DENIED` audit entry.
- **Immutable Audit Log**: Every entry in `audit_logs` computes `entry_hash` as SHA-256 over `prev_hash` and canonical event fields. PostgreSQL blocks `UPDATE` and `DELETE` via `trg_audit_logs_no_update_delete`.

## Frontend Structure and Run Instructions

- **Layout**: `frontend/src/api` (typed API client & session expiry handling), `frontend/src/features/auth` & `shell` (`AuthContext`, route/role guards, console chrome), `frontend/src/hooks` (`useFleet` live status polling), `frontend/src/pages` (`LoginPage`, `FleetOverviewPage`, `MachineDetailPage`), and `frontend/src/styles` (`tokens.css` and locally bundled fonts).
- **Environment**: Copy `frontend/.env.example` to `frontend/.env` as needed (`VITE_API_BASE_URL` and `VITE_FLEET_POLL_INTERVAL_MS`, defaulting to `5000` ms).
- **Run & Verify (PowerShell)**:
  - Install dependencies: `Set-Location frontend; npm ci`
  - Start dev server (`http://127.0.0.1:5173`, proxying `/api` to `http://127.0.0.1:8000`): `npm run dev -- --host 127.0.0.1`
  - Run lint, tests, and production build:
    - `npm run lint`
    - `npm run test -- --run`
    - `npm run build`
- **Constraints**: Local-only assets and CSS variables (`tokens.css`); no external CDNs, no emojis or decorative gradients, and PostgreSQL 16 (no SQLite).
