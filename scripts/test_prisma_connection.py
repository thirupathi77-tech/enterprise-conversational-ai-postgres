"""Verify pooled Prisma connections + read-only transaction behavior."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _env import load_dotenv  # noqa: E402

from app.db.engine import check_connection, execute_readonly, make_engine  # noqa: E402

if __name__ == "__main__":
    load_dotenv(str(ROOT / ".env"))
    for name in ("SOURCE_DATABASE_URL", "APP_DATABASE_URL"):
        if not os.getenv(name):
            raise SystemExit(f"Missing {name} in .env (pooled Prisma connection string)")
    source = make_engine(os.environ["SOURCE_DATABASE_URL"])
    app = make_engine(os.environ["APP_DATABASE_URL"])
    print("source:", check_connection(source)[:60])
    print("app:", check_connection(app)[:60])
    result = execute_readonly(
        source,
        "SELECT account_status, COUNT(*) AS accounts FROM collections.accounts GROUP BY account_status ORDER BY account_status",
    )
    print("synthetic accounts by status:", result.rows)
    print("read-only pooled connection test passed")
