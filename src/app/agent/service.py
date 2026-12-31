"""Wire settings/env into AgentDeps (catalog auto-discovery included)."""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

from app.agent.graph import AgentDeps, run_agent
from app.catalog.discovery import discover_catalog
from app.db.engine import execute_readonly, make_engine
from app.llm.ollama_client import OllamaClient

ROOT = Path(__file__).resolve().parents[3]
_SESSIONS: dict[str, dict] = {}
_FOLLOWUP = re.compile(r"^(only|just|now|and|what about|break|split|group|filter|same|those|that|it\b)", re.I)

def expand_followup(question, session_id):
    prev = _SESSIONS.get(session_id) if session_id else None
    if not prev or not _FOLLOWUP.search(question.strip()):
        return question
    return (f"Previous question: {prev['question']}\nPrevious SQL: {prev['sql']}\n"
            f"Follow-up: {question}\nGenerate one complete SQL query that applies "
            f"the follow-up change to the previous query, keeping its filters unless changed.")

def catalog_answer(question, catalog):
    q = question.lower()  # FORCE-META
    if any(w in q for w in ["table","schema","column","what data","what can i ask","foreign key","relationship"]) and not any(w in q for w in ["balance","payment amount","delinquent accounts","how many accounts","total payments","total balance"]):
        tables0=catalog.get("tables",[]); names0=[f"{x['schema']}.{x['name']}" for x in tables0]
        return {"status":"ok","answer":f"{len(tables0)} approved tables: {', '.join(names0)}","rows":[{"schema":x["schema"],"table":x["name"],"columns":len(x["columns"])} for x in tables0],"generated_sql":"","validated_sql":"","tables_used":names0,"clarification_needed":"","truncated":False}; tables = catalog.get("tables", [])
    names = [f"{x['schema']}.{x['name']}" for x in tables]
    base = {"status": "ok", "generated_sql": "", "validated_sql": "",
            "tables_used": names, "clarification_needed": "", "truncated": False}
    if re.search(r"how many (tables|schemas)|number of (tables|schemas)|list.*(tables|schemas)|what tables|which tables", q):
        schemas = sorted({x["schema"] for x in tables})
        rows = [{"schema": x["schema"], "table": x["name"], "columns": len(x["columns"])} for x in tables]
        return {**base, "rows": rows, "answer": f"{len(tables)} approved tables in {len(schemas)} schema(s) ({', '.join(schemas)}): {', '.join(names)}"}
    return None


def load_dotenv_file() -> None:
    """Load project .env without overriding real environment variables."""
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def load_catalog() -> dict:
    load_dotenv_file()
    path = ROOT / "catalog" / "schema_catalog.json"
    ttl_hours = float(os.getenv("CATALOG_TTL_HOURS", "24"))
    if path.exists() and (time.time() - path.stat().st_mtime) < ttl_hours * 3600:
        return json.loads(path.read_text(encoding="utf-8"))
    schemas = tuple(s.strip() for s in os.getenv("APPROVED_SCHEMAS", "collections").split(",") if s.strip())
    catalog = discover_catalog(make_engine(os.environ["SOURCE_DATABASE_URL"]), schemas)
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    return catalog


def ask(question: str, session_id: str = "") -> dict:
    if question.strip().lower().strip("!.? ") in {"hi","hello","hey","hellow","good morning","good afternoon","good evening"}:  # GREETING
        return {"status":"ok","answer":"Hello! Ask me about accounts, customers, or payments. Example: How many delinquent accounts?","rows":[],"generated_sql":"","validated_sql":"","tables_used":[],"clarification_needed":"","truncated":False}
    load_dotenv_file()
    max_rows = int(os.getenv("MAX_RESULT_ROWS", "500"))
    engine = make_engine(os.environ["SOURCE_DATABASE_URL"])
    deps = AgentDeps(
        client=OllamaClient(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
            model=os.getenv("LLM_MODEL", "qwen3:4b"),
            num_ctx=int(os.getenv("LLM_NUM_CTX", "2048")),
            num_predict=int(os.getenv("LLM_NUM_PREDICT", "384")),
            keep_alive=os.getenv("LLM_KEEP_ALIVE", "30s"),
        ),
        catalog=load_catalog(),
        glossary_path=ROOT / "catalog" / "business_glossary.yaml",
        execute=lambda sql: execute_readonly(
            engine, sql,
            timeout_seconds=int(os.getenv("QUERY_TIMEOUT_SECONDS", "20")),
            max_rows=max_rows),
        max_rows=max_rows,
    )
    meta = catalog_answer(question, deps.catalog)
    if meta:
        return meta
    state = run_agent(deps, expand_followup(question, session_id))
    result = {k: state.get(k) for k in
              ("status", "answer", "rows", "generated_sql", "validated_sql",
               "tables_used", "clarification_needed", "truncated")}
    if session_id and result.get("status") == "ok" and result.get("validated_sql"):
        _SESSIONS[session_id] = {"question": question, "sql": result["validated_sql"]}
    return result
