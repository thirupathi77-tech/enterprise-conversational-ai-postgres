"""Discover approved schema metadata and write catalog/schema_catalog.json."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _env import load_dotenv  # noqa: E402

from app.catalog.discovery import discover_catalog  # noqa: E402
from app.db.engine import make_engine  # noqa: E402

if __name__ == "__main__":
    load_dotenv(str(ROOT / ".env"))
    url = os.getenv("SOURCE_DATABASE_URL")
    if not url:
        raise SystemExit("Missing SOURCE_DATABASE_URL in .env")
    schemas = tuple(s.strip() for s in os.getenv("APPROVED_SCHEMAS", "collections").split(",") if s.strip())
    catalog = discover_catalog(make_engine(url), schemas)
    out = ROOT / "catalog" / "schema_catalog.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    for table in catalog["tables"]:
        cols = ", ".join(c["name"] for c in table["columns"])
        print(f"{table['schema']}.{table['name']} ({table['kind']}): {cols}")
    print(f"catalog written: {out} ({len(catalog['tables'])} tables/views)")
