# Phase 1 checklist

- [x] Architecture approved (B target, A first)
- [x] Repository/module skeleton
- [x] Environment-specific configuration (local/org), org has no default secrets
- [x] FastAPI health/readiness endpoints
- [x] Streamlit placeholder UI (chat arrives Phase 8)
- [x] Docker Compose: source DB, app DB (pgvector-ready), Ollama, API; localhost-only ports
- [x] Synthetic banking/collections schema + read-only role
- [x] License inventory + ADR
- [x] Config/health tests

## Owner decisions needed before Phase 2/4 sizing
- [ ] Personal PC RAM and GPU/VRAM (decides Qwen 7B vs 14B vs 32B)
- [ ] Approximate approved tables/views in organization DB (decides RAG urgency)
- [ ] Row-level security by user/group required? (decides views/RLS design)

## Acceptance
Fresh clone: install, copy .env.example to .env, run API, GET /health returns ok, pytest passes.
