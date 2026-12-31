# Enterprise Conversational AI Agent with PostgreSQL

Production-oriented natural-language-to-PostgreSQL chatbot.

**Approved architecture:** Architecture B as target (PostgreSQL + pgvector + local LLM + RAG + Text-to-SQL + LangGraph), delivered Architecture A first (prove safe Text-to-SQL, add pgvector/RAG in Phase 10).

## Phase 1 status
Repository skeleton, environment-specific configuration, FastAPI health endpoints, Streamlit placeholder, local Docker services, synthetic banking/collections schema, license inventory, and tests.

No Text-to-SQL execution yet. That starts after Phase 2/3 foundations.

## Environments
- `APP_ENV=local`: personal PC, synthetic data only, local Ollama.
- `APP_ENV=org`: organization on-premises, approved LLM/runtime, SSO/AD later, vault-managed secrets. No default secrets are allowed in `org`.

Copy `.env.example` to `.env` for local development. Never commit `.env`. Never put organization data or credentials on a personal PC.

## Run locally (without Docker for the API)
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev,ui]"
cp .env.example .env   # Windows: copy .env.example .env
uvicorn app.main:app --app-dir src --reload --port 8000
```
Health check: http://127.0.0.1:8000/health

Streamlit placeholder:
```bash
streamlit run ui/streamlit_app.py
```

## Run local infrastructure with Docker
```bash
docker compose up -d source-db app-db ollama
docker compose ps
```
Ports bind to `127.0.0.1` only. Pull the model separately after checking your hardware:
```bash
docker compose exec ollama ollama pull qwen2.5-coder:7b
# Use qwen2.5-coder:14b if you have 32 GB RAM / 12-16 GB VRAM.
```
Note: Docker Desktop may require a paid subscription in larger organizations. Docker Engine/Podman or an organization-approved runtime may be required on-premises.

## Tests
```bash
pytest
python scripts/check_environment.py
```

## Security rules (non-negotiable)
1. Read-only database role only; approved schemas/views only.
2. Generated SQL must pass SQLGlot validation before execution.
3. Query timeout + row limit + EXPLAIN cost guard.
4. No sensitive result rows in logs.
5. Secrets outside source code.
6. Personal PC = synthetic data only.

## Prisma Postgres synthetic POC (chosen option)
1. In Prisma Console create two free databases: `banking-synthetic-source` and `agent-app`.
2. Copy `.env.prisma.example` to `.env`. Put pooled strings in `SOURCE_DATABASE_URL`/`APP_DATABASE_URL`
   and direct strings in `PRISMA_SOURCE_DIRECT_URL`/`PRISMA_APP_DIRECT_URL`. Never share/commit them.
3. Install and set up:
```bash
pip install -e ".[dev,ui]"
python scripts/setup_prisma_dbs.py
python scripts/test_prisma_connection.py
```
Synthetic data only. Prisma has no custom read-only roles; see `docs/online-postgres-prisma.md`.
