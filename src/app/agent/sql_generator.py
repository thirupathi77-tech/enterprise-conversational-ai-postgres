"""Phase 5: natural language -> SQL generation (NOT executed).

Execution happens only after Phase 6 SQLGlot validation. The prompt is kept
compact to fit the 2048-token low-memory context on an 8 GB MacBook:
approved tables/columns only, sensitive-flagged columns hidden, business
definitions and one example included. Structured JSON output prevents the
model from rambling instead of returning SQL.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from app.catalog.selector import select_tables
def vector_catalog(question,catalog):
    import os
    if len(catalog.get("tables",[]))<=8 or os.getenv("VECTOR_RETRIEVAL","1") in {"0","false"}: return None
    try:
        from app.agent.service import load_dotenv_file
        from app.catalog.vector import search_tables
        from app.db.engine import make_engine
        from app.llm.ollama_client import OllamaClient
        load_dotenv_file()
        client=OllamaClient(base_url=os.getenv("OLLAMA_BASE_URL","http://127.0.0.1:11434"),model=os.getenv("EMBED_MODEL","nomic-embed-text"),keep_alive=os.getenv("LLM_KEEP_ALIVE","30s"))
        return search_tables(make_engine(os.environ["APP_DATABASE_URL"]),client.embed,question,catalog)
    except Exception: return None

SQL_SCHEMA = {
    "type": "object",
    "properties": {
        "sql": {"type": "string"},
        "tables_used": {"type": "array", "items": {"type": "string"}},
        "clarification_needed": {"type": "string"},
    },
    "required": ["sql", "tables_used", "clarification_needed"],
}

SYSTEM = """/no_think
You are a PostgreSQL SQL generator for banking collections data.
Rules:
- Output JSON only, matching the schema. No explanation, no markdown.
- Generate exactly one read-only SELECT (or WITH ... SELECT) query.
- Use only the tables and columns listed. Never invent tables/columns.
- Use the business definitions exactly (e.g. delinquent = account_status = 'delinquent').
- Always end with LIMIT 500 unless it is a single aggregate row.
- Keep SQL compact: short aliases, no unnecessary joins.
- Column ownership: state_code/customer_segment only on customers; account_status/product_type/current_balance/days_past_due only on accounts; amount/channel/payment_date only on payments. Never invent a.state_code.
- If question mentions multiple statuses, use account_status IN (...), never only one.
- Total payments requires JOIN payments ON payments.account_id=accounts.account_id; use COUNT(DISTINCT accounts.account_id) for account count to avoid payment fan-out.
- Never explain SQL in clarification_needed; return SQL when tables/columns exist.
- Exact values: account_status in ('current','delinquent','charged_off'); product_type in ('credit_card','loan'); customer_segment in ('retail','small_business'); channel in ('online','mobile','phone'); state_code is 2-letter code (Illinois=IL, Texas=TX).
- 'current accounts' means account_status='current'. Channel filters use payments.channel, never product_type. Segment filters use customers.customer_segment.
- If SELECT has aggregate plus non-aggregate columns, GROUP BY every non-aggregate column. 'by X' always means GROUP BY X.
- Count questions return COUNT(*); list questions return identifying columns; never join unless needed.
- If the question cannot be answered from the listed tables, set sql to ""
  and put a short question in clarification_needed. Otherwise clarification_needed = "".
"""

def normalize_sql(sql: str) -> str:
    import re
    sql=sql.strip().removeprefix("```sql").removeprefix("```").removesuffix("```").strip().rstrip(";")
    sql=sql.replace("delin:quent","delinquent").replace("delin:delinquent","delinquent")
    sql=re.sub(r"\.customer(?![_a-z])",".customer_id",sql)
    sql=re.sub(r"\.customer_id\.customer_id",".customer_id",sql)
    sql=re.sub(r"\.state(?![_a-z])",".state_code",sql)
    sql=re.sub(r"(days_past)(?::|_due\s*:\s*)(\d+)",r"days_past_due BETWEEN 30 AND \2",sql)
    sql=re.sub(r"LIMIT\s+\d+:\d+","LIMIT 500",sql,flags=re.I)
    return sql


@dataclass
class GeneratedSQL:
    sql: str
    tables_used: list[str]
    clarification_needed: str = ""


def compact_catalog(catalog: dict) -> str:
    lines = []
    for table in catalog.get("tables", []):
        cols = [c["name"] for c in table["columns"] if not c.get("sensitive_flag")]
        lines.append(f"{table['schema']}.{table['name']}({', '.join(cols)})")
    return "\n".join(lines)


def glossary_text(path: Path) -> str:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    lines = [f"- {name}: {term['definition']}" for name, term in data.get("terms", {}).items()]
    lines += [f"- join: {j}" for j in data.get("joins", [])]
    for ex in data.get("example_questions", [])[:1]:
        lines.append(f"Example Q: {ex['question']}\nExample SQL: {' '.join(ex['sql'].split())}")
    return "\n".join(lines)


def build_user_prompt(question: str, catalog: dict, glossary_path: Path) -> str:
    return (f"Tables:\n{compact_catalog(vector_catalog(question, catalog) or select_tables(question, catalog))}\n\n"
            f"Business definitions:\n{glossary_text(glossary_path)}\n\n"
            f"Question: {question}")


def generate_sql(client, question: str, catalog: dict, glossary_path: Path, feedback: str = "") -> GeneratedSQL:
    prompt = build_user_prompt(question, catalog, glossary_path)
    if feedback:
        prompt += f"\n\nPrevious SQL was rejected: {feedback}\nGenerate corrected SQL."
    try:
        result = client.chat_json(SYSTEM, prompt, SQL_SCHEMA)
    except Exception:
        result = client.chat_json(
            SYSTEM, prompt + "\n\nPrevious output was invalid or truncated JSON. "
            "Return complete valid JSON only, with compact SQL and short aliases.",
            SQL_SCHEMA)
    sql = normalize_sql(result.get("sql") or "")
    clarification = (result.get("clarification_needed") or "").strip()
    if clarification:
        return GeneratedSQL("", [], clarification)
    if sql and not sql.lower().startswith(("select", "with")):
        return GeneratedSQL("", [], f"Generated non-SELECT SQL, blocked before validation: {sql[:80]}")
    return GeneratedSQL(sql, list(result.get("tables_used") or []), clarification)
