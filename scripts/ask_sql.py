"""Phase 5: ask a question, print generated SQL. NOT executed (Phase 6 validates)."""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _env import load_dotenv  # noqa: E402

from app.agent.sql_generator import generate_sql  # noqa: E402
from app.llm.ollama_client import OllamaClient  # noqa: E402

if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "How many delinquent accounts?"
    load_dotenv(str(ROOT / ".env"))
    catalog_path = ROOT / "catalog" / "schema_catalog.json"
    if not catalog_path.exists():
        raise SystemExit("Missing catalog/schema_catalog.json - run: python scripts/discover_catalog.py")
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    client = OllamaClient(
        base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        model=os.getenv("LLM_MODEL", "qwen3:4b"),
        num_ctx=int(os.getenv("LLM_NUM_CTX", "2048")),
        num_predict=int(os.getenv("LLM_NUM_PREDICT", "128")),
        keep_alive=os.getenv("LLM_KEEP_ALIVE", "30s"),
    )
    start = time.time()
    result = generate_sql(client, question, catalog, ROOT / "catalog" / "business_glossary.yaml")
    print(f"question: {question}")
    print(f"latency: {time.time()-start:.1f}s")
    if result.clarification_needed:
        print("clarification_needed:", result.clarification_needed)
    print("tables_used:", result.tables_used)
    print("sql:", result.sql)
    print("(not executed - Phase 6 validates first)")
