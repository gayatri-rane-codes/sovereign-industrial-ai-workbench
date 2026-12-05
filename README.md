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
