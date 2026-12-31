"""Print Phase 1 environment readiness without exposing secrets."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app.config import Settings  # noqa: E402

if __name__ == "__main__":
    s = Settings.from_env()
    print(f"env={s.app_env} model={s.llm_model} schemas={','.join(s.approved_schemas)}")
    print(f"ollama={s.ollama_base_url} timeout={s.query_timeout_seconds}s max_rows={s.max_result_rows}")
    print("config ok (secrets not shown)")
