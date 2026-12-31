# Online PostgreSQL option: Prisma Postgres (free)

## Verdict
Usable for the personal-PC POC with synthetic data only. Not for organization data,
and not a substitute for the on-premises design.

## Why it can work
- Standard PostgreSQL wire protocol: SQLAlchemy/psycopg connect normally.
- Free tier is enough for a small synthetic schema and pgvector is supported,
  so Phase 10 RAG can also be prototyped there.
- Same codebase: only SOURCE_DATABASE_URL / APP_DATABASE_URL change.

## Important limitation
Prisma Postgres does not support custom database roles, and every credential has
full access to its database. That means our preferred read-only DB role
(app_readonly, SELECT on approved views only) cannot be enforced there.
Protection would rely only on the SQLGlot validator + read-only transaction +
timeouts/row limits in the application. Acceptable for throwaway synthetic data;
not acceptable for enterprise data.

## Rules if used
1. Two separate databases: one synthetic source DB, one app DB.
2. Synthetic data only. No organization schema names/data if policy forbids it.
3. Pooled connection string in the app; direct string only for setup/migrations.
4. Credentials only in .env / secret manager, never in git or chat.
5. Remember free-tier operation/storage limits; each SQL statement counts.
6. Keep local Docker PostgreSQL as the reference environment for role/permission tests.
