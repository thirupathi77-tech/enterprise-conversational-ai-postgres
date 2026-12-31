"""Phase 6: question -> SQL -> validate -> read-only execute -> answer rows."""
import json
import os
import sys
import time
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _env import load_dotenv  # noqa: E402

from app.agent.sql_generator import generate_sql  # noqa: E402
from app.catalog.discovery import discover_catalog  # noqa: E402
from app.db.engine import execute_readonly, make_engine  # noqa: E402
from app.llm.ollama_client import OllamaClient  # noqa: E402
from app.security.sql_validator import SQLValidationError, validate_sql  # noqa: E402

if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "How many delinquent accounts?"
    load_dotenv(str(ROOT / ".env"))
    catalog_path = ROOT / "catalog" / "schema_catalog.json"
    if not catalog_path.exists():
        print("catalog missing - discovering approved schema metadata first...")
        schemas = tuple(s.strip() for s in os.getenv("APPROVED_SCHEMAS", "collections").split(",") if s.strip())
        catalog = discover_catalog(make_engine(os.environ["SOURCE_DATABASE_URL"]), schemas)
        catalog_path.parent.mkdir(exist_ok=True)
        catalog_path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
        print(f"catalog written: {catalog_path} ({len(catalog['tables'])} tables/views)")
    else:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    client = OllamaClient(
        base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        model=os.getenv("LLM_MODEL", "qwen3:4b"),
        num_ctx=int(os.getenv("LLM_NUM_CTX", "2048")),
        num_predict=int(os.getenv("LLM_NUM_PREDICT", "128")),
        keep_alive=os.getenv("LLM_KEEP_ALIVE", "30s"),
    )
    start = time.time()
    generated = generate_sql(client, question, catalog, ROOT / "catalog" / "business_glossary.yaml")
    print(f"question: {question}")
    if generated.clarification_needed or not generated.sql:
        print("clarification_needed:", generated.clarification_needed or "Could not generate SQL")
        raise SystemExit(0)
    print("generated_sql:", generated.sql)
    try:
        validated = validate_sql(generated.sql, catalog, max_rows=int(os.getenv("MAX_RESULT_ROWS", "500")))
    except SQLValidationError as exc:
        print("BLOCKED by validator:", exc)
        raise SystemExit(1) from exc
    print("validated_sql:", validated.sql)
    print("tables_used:", validated.tables_used)
    result = execute_readonly(
        make_engine(os.environ["SOURCE_DATABASE_URL"]), validated.sql,
        timeout_seconds=int(os.getenv("QUERY_TIMEOUT_SECONDS", "20")),
        max_rows=int(os.getenv("MAX_RESULT_ROWS", "500")),
    )
    print(f"latency: {time.time()-start:.1f}s  rows: {len(result.rows)}  truncated: {result.truncated}")
    for row in result.rows:
        print({k: (float(v) if isinstance(v, Decimal) else v) for k, v in row.items()})
