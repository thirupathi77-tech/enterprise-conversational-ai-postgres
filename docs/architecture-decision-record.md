# ADR-001: Architecture B target, Architecture A first

Date: 2026-12-30
Status: Approved by project owner

## Decision
Build a modular monolith: Streamlit POC UI -> FastAPI -> LangGraph workflow -> Ollama/Qwen2.5-Coder -> SQLGlot validator -> read-only PostgreSQL executor.

Add pgvector RAG in Phase 10 inside a separate application PostgreSQL database. Do not add Qdrant/Chroma or microservices for the POC.

## Reasons
- Prove safe Text-to-SQL before adding retrieval complexity.
- FastAPI gives an enterprise API/auth boundary; Streamlit can be replaced later.
- pgvector avoids operating a second database platform.
- Read-only views + validator + timeouts/row limits provide defense in depth.
- Same codebase for personal PC and organization on-premises; only configuration changes.

## Consequences
- A curated schema/business catalog is required; model quality alone is not enough.
- Organization deployment still needs model/license approval, SSO/AD, vault secrets, DBA-approved views/roles, monitoring, and security review.
