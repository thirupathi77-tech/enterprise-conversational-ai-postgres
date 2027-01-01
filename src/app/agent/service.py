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

def expand_followup(question: str, session_id: str) -> str:
    prev = _SESSIONS.get(session_id) if session_id else None
    if not prev or not _FOLLOWUP.search(question.strip()):
        return question
    return (f"Previous question: {prev['question']}\nPrevious SQL: {prev['sql']}\n"
            f"Follow-up: {question}\nGenerate one complete SQL query that applies "
            f"the follow-up change to the previous query, keeping its filters unless changed.")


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


def catalog_answer(question: str, catalog: dict) -> dict | None:
    """Answer database/business knowledge questions instantly, no LLM."""
    q = question.lower().strip()
    tables = catalog.get("tables", [])
    names = [f"{t['schema']}.{t['name']}" for t in tables]
    schemas = sorted({t["schema"] for t in tables})
    base = {"status": "ok", "generated_sql": "", "validated_sql": "",
            "tables_used": names, "clarification_needed": "", "truncated": False}
    if re.search(r"schemas? (are )?approved|approved schemas?|(how many|total|count of|number of) (tables|schemas)|tables in|list.*(tables|schemas)|what tables|which tables|what data|available data|what can (i|you) ask", q):
        rows = [{"schema": t["schema"], "table": t["name"], "columns": len(t["columns"])} for t in tables]
        return {**base, "rows": rows, "answer": f"{len(tables)} approved tables in {len(schemas)} schema(s) ({', '.join(schemas)}): {', '.join(names)}"}
    if re.search(r"columns? (in|of)|describe|schema of", q):
        for t in tables:
            if t["name"] in q:
                cols = [c["name"] for c in t["columns"] if not c.get("sensitive_flag")]
                return {**base, "rows": [{"column": c} for c in cols], "answer": f"{t['schema']}.{t['name']} has {len(cols)} visible columns: {', '.join(cols)}"}
    if re.search(r"relationship|related|join|foreign key|primary key|how.*(connect|link)", q):
        return {**base, "rows": [], "answer": "Relationships: accounts.customer_id joins customers.customer_id; payments.account_id joins accounts.account_id."}
    if re.search(r"what (is|does|means)|define|definition|meaning of", q):
        try:
            import yaml
            g = yaml.safe_load((ROOT / "catalog" / "business_glossary.yaml").read_text()) or {}
            for term, info in (g.get("terms") or {}).items():
                if term.replace("_", " ") in q or term in q:
                    return {**base, "rows": [{"term": term, "definition": info.get("definition", ""), "table": info.get("table", "")}], "answer": f"{term.replace('_', ' ')}: {info.get('definition', '')} (table: {info.get('table', '')})"}
            return {**base, "rows": [], "answer": "I know these business terms: " + ", ".join((g.get("terms") or {}).keys())}
        except Exception:
            pass
    return None


def _ask_inner(question: str, session_id: str = "") -> dict:
    if question.strip().lower().strip("!.? ").split()[0] in {"hi","hello","hey","hellow"} or question.strip().lower().startswith(("good morning","good afternoon","good evening")):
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
    q=question.lower()
    if re.search(r"\b(bad|best|worst|good|important|risky|problem|performer)\b",q) and not re.search(r"balance|delinquent|charged|past due|status|amount|\\bcount\\b",q):
        msg="Please clarify the measure: balance, payments, delinquency, charged-off status, or days past due?"
        return {"status":"clarification_needed","answer":msg,"rows":[],"generated_sql":"","validated_sql":"","tables_used":[],"clarification_needed":msg,"truncated":False}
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


def ask(question: str, session_id: str = "", user_id: str = "local-user") -> dict:
    start=time.time(); result=_ask_inner(question,session_id)
    try:
        from app.audit import log_audit
        load_dotenv_file(); log_audit(question,session_id,result,(time.time()-start)*1000,user_id)
    except Exception: pass
    return result
