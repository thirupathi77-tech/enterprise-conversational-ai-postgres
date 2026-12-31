"""Phase 2: PostgreSQL connectivity with read-only execution guardrails.

IMPORTANT: execute_readonly() must only receive SQL that has passed the
Phase 6 SQLGlot validator. In Phase 2 it is used only by connection tests
with fixed SQL. Defense in depth: read-only transaction + statement timeout
+ row cap here; approved views/roles in the database where supported
(local/on-prem). Prisma Postgres has no custom roles, so app-layer controls
are the only lock there -- synthetic data only.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine


def normalize_database_url(url: str) -> str:
    """Accept Prisma postgres:// URLs and return a SQLAlchemy/psycopg URL."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


def make_engine(url: str) -> Engine:
    return create_engine(
        normalize_database_url(url),
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        pool_recycle=300,
    )


@dataclass
class QueryResult:
    columns: list[str]
    rows: list[dict[str, Any]]
    truncated: bool


def check_connection(engine: Engine) -> str:
    with engine.connect() as conn:
        return str(conn.execute(text("SELECT version()")).scalar_one())


def execute_readonly(
    engine: Engine,
    sql: str,
    params: dict[str, Any] | None = None,
    *,
    timeout_seconds: int = 20,
    max_rows: int = 500,
) -> QueryResult:
    """Run one already-validated SELECT in a read-only transaction."""
    with engine.connect() as conn, conn.begin():
        conn.execute(text("SET TRANSACTION READ ONLY"))
        conn.execute(
            text("SELECT set_config('statement_timeout', :ms, true)"),
            {"ms": str(timeout_seconds * 1000)},
        )
        result = conn.exec_driver_sql(sql, params or {}) if params else conn.exec_driver_sql(sql)
        columns = list(result.keys())
        fetched = result.fetchmany(max_rows + 1)
        truncated = len(fetched) > max_rows
        rows = [dict(zip(columns, row)) for row in fetched[:max_rows]]
        return QueryResult(columns=columns, rows=rows, truncated=truncated)
