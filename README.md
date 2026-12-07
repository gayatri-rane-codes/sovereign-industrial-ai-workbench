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
- Run tests: `$env:PYTHONPATH="backend"; .\.venv\Scripts\pytest.exe -v backend\tests`
- Run API: `$env:PYTHONPATH="backend"; .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000`

## Authentication and Audit

The backend provides local identity management, role-based access control, and an append-only SHA-256 hash-chained audit log under /api/v1:

- **Authentication**: Passwords use rgon2-cffi with a minimum length of 12 characters. Login (/api/v1/auth/login) enforces per-username and per-IP rate limiting and issues HS256 JWT access tokens containing sub, ole, exp, and jti. Current user profile lookup is available at GET /api/v1/auth/me.
- **RBAC**: Roles follow ADMIN > ENGINEER > VIEWER enforced via equire_role(*roles). Unauthorized role access returns HTTP 403 and records an ACCESS_DENIED audit entry.
- **User Administration**: POST /api/v1/users, GET /api/v1/users, and PATCH /api/v1/users/{id} allow ADMIN users to provision users and update ole or is_active status. Initial users are seeded from environment variables via python -m app.cli seed-users.
- **Immutable Audit Log**: Every entry in udit_logs computes entry_hash as SHA-256 over prev_hash and canonical event fields without storing passwords or tokens. Application code is append-only, PostgreSQL blocks UPDATE and DELETE via 	rg_audit_logs_no_update_delete, and GET /api/v1/audit and GET /api/v1/audit/verify expose filtered log queries and chain verification to ADMIN callers.
