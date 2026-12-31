"""Create synthetic schema/tables in Prisma Postgres.

Reads DIRECT connection strings from .env:
  PRISMA_SOURCE_DIRECT_URL=postgres://...@db.prisma.io:5432/postgres?sslmode=require
  PRISMA_APP_DIRECT_URL=postgres://...@db.prisma.io:5432/postgres?sslmode=require
Never paste these credentials into chat or git.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _env import load_dotenv  # noqa: E402

import psycopg  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def run_sql(env_name: str, sql_path: Path) -> None:
    url = os.getenv(env_name)
    if not url:
        raise SystemExit(f"Missing {env_name} in .env (direct Prisma connection string)")
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute(sql_path.read_text(encoding="utf-8"))
    print(f"ok: {sql_path.name} applied via {env_name}")


if __name__ == "__main__":
    load_dotenv(str(ROOT / ".env"))
    run_sql("PRISMA_SOURCE_DIRECT_URL", ROOT / "db/prisma/01_source_synthetic.sql")
    run_sql("PRISMA_APP_DIRECT_URL", ROOT / "db/prisma/02_app_db.sql")
    print("Prisma synthetic POC databases are ready.")
