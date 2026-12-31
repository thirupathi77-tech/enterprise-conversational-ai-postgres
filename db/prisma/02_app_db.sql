-- Prisma Postgres APP database setup (sessions/audit; pgvector for Phase 10).
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS chat_sessions (
    session_id TEXT PRIMARY KEY, user_id TEXT NOT NULL DEFAULT 'local-user',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS query_audit (
    audit_id BIGSERIAL PRIMARY KEY, session_id TEXT, user_id TEXT NOT NULL DEFAULT 'local-user',
    question_hash TEXT, generated_sql_redacted TEXT, tables_touched TEXT[],
    row_count INTEGER, latency_ms INTEGER, status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now());
-- No sensitive result rows are stored in query_audit.
