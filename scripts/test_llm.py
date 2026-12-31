"""Phase 4 smoke test: Ollama health + one SQL-shaped answer (not executed)."""
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _env import load_dotenv  # noqa: E402

from app.llm.ollama_client import OllamaClient  # noqa: E402

if __name__ == "__main__":
    load_dotenv(str(ROOT / ".env"))
    client = OllamaClient(
        base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        model=os.getenv("LLM_MODEL", "qwen3:4b"),
        num_ctx=int(os.getenv("LLM_NUM_CTX", "2048")),
        num_predict=int(os.getenv("LLM_NUM_PREDICT", "128")),
        keep_alive=os.getenv("LLM_KEEP_ALIVE", "30s"),
    )
    models = client.health()
    print("ollama models:", models)
    if client.model not in models:
        raise SystemExit(f"Model {client.model} not pulled yet. Run: ollama pull {client.model}")
    start = time.time()
    answer = client.chat(
        system="You write PostgreSQL SELECT queries only. Reply with SQL only, no explanation.",
        user=("Tables: collections.accounts(account_id, customer_id, account_status, current_balance). "
              "Question: How many delinquent accounts?"),
    )
    print(f"model={client.model} latency={time.time()-start:.1f}s")
    print(answer)
    print("llm smoke test passed (SQL not executed)")
