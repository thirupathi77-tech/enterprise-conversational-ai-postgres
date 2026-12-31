"""Refresh catalog from DB and print what changed (added/removed/altered)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).parent))
from _env import load_env
load_env()
import os
from app.catalog.discovery import discover_catalog
from app.db.engine import make_engine

root = Path(__file__).resolve().parents[1]
path = root / "catalog" / "schema_catalog.json"
old = json.loads(path.read_text()) if path.exists() else {"tables": []}
schemas = tuple(s.strip() for s in os.getenv("APPROVED_SCHEMAS", "collections").split(",") if s.strip())
new = discover_catalog(make_engine(os.environ["SOURCE_DATABASE_URL"]), schemas)
def index(cat):
    return {f"{t['schema']}.{t['name']}": {c["name"] for c in t["columns"]} for t in cat["tables"]}
o, n = index(old), index(new)
for name in sorted(n.keys() - o.keys()): print(f"+ table {name}")
for name in sorted(o.keys() - n.keys()): print(f"- table {name}")
for name in sorted(o.keys() & n.keys()):
    for c in sorted(n[name] - o[name]): print(f"+ column {name}.{c}")
    for c in sorted(o[name] - n[name]): print(f"- column {name}.{c}")
path.write_text(json.dumps(new, indent=2))
print(f"catalog refreshed: {len(new['tables'])} tables")
