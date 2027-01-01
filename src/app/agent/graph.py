"""Phase 7: LangGraph orchestration.

Flow: generate -> validate -> execute -> explain.
Validation failure routes back to generate with the error as feedback,
max 1 repair. Clarification ends the flow without executing anything.
Explanation is deterministic (no second LLM call): saves RAM/time on 8 GB.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, TypedDict
from uuid import UUID

from langgraph.graph import END, StateGraph

from app.agent.sql_generator import generate_sql
from app.security.sql_validator import SQLValidationError, validate_sql


class AgentState(TypedDict, total=False):
    question: str
    generated_sql: str
    validated_sql: str
    tables_used: list[str]
    clarification_needed: str
    validation_error: str
    repair_attempts: int
    rows: list[dict[str, Any]]
    truncated: bool
    answer: str
    status: str


@dataclass
class AgentDeps:
    client: Any
    catalog: dict
    glossary_path: Path
    execute: Callable[[str], Any]  # validated SQL -> QueryResult-like
    max_rows: int = 500
    max_repairs: int = 2


def _clean(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    return value


def explain(rows: list[dict], truncated: bool) -> str:
    if not rows:
        return "No matching rows found."
    if len(rows) == 1 and len(rows[0]) == 1:
        key, value = next(iter(rows[0].items()))
        return f"{key.replace('_', ' ')}: {_clean(value)}"
    lines = [", ".join(f"{k}={_clean(v)}" for k, v in row.items()) for row in rows[:10]]
    suffix = f" (showing first 10 of {len(rows)} rows)" if len(rows) > 10 else ""
    if truncated:
        suffix += " Result was truncated at the row limit."
    return "; ".join(lines) + suffix


def build_graph(deps: AgentDeps):
    def generate(state: AgentState) -> AgentState:
        feedback = state.get("validation_error", "")
        result = generate_sql(deps.client, state["question"], deps.catalog,
                              deps.glossary_path, feedback=feedback)
        return {"generated_sql": result.sql, "tables_used": result.tables_used,
                "clarification_needed": result.clarification_needed, "validation_error": ""}

    def validate(state: AgentState) -> AgentState:
        try:
            validated = validate_sql(state["generated_sql"], deps.catalog, max_rows=deps.max_rows)
        except SQLValidationError as exc:
            return {"validation_error": str(exc),
                    "repair_attempts": state.get("repair_attempts", 0) + 1}
        return {"validated_sql": validated.sql, "tables_used": validated.tables_used,
                "validation_error": ""}

    def execute(state: AgentState) -> AgentState:
        try:
            result = deps.execute(state["validated_sql"])
        except Exception as exc:
            return {"rows": [], "truncated": False,
                    "repair_attempts": state.get("repair_attempts", 0) + 1,
                    "validation_error": f"Execution failed, fix SQL (check GROUP BY and aliases): {type(exc).__name__}: {exc}"}
        rows = [{k: _clean(v) for k, v in row.items()} for row in result.rows]
        return {"rows": rows, "truncated": result.truncated}

    def finish(state: AgentState) -> AgentState:
        if state.get("clarification_needed") or not state.get("generated_sql"):
            return {"status": "clarification_needed",
                    "answer": state.get("clarification_needed") or "Please clarify the question.",
                    "rows": []}
        if state.get("validation_error"):
            return {"status": "blocked",
                    "answer": f"Generated SQL was blocked by validation: {state['validation_error']}",
                    "rows": []}
        return {"status": "ok", "answer": explain(state.get("rows", []), state.get("truncated", False))}

    def after_generate(state: AgentState) -> str:
        return "finish" if (state.get("clarification_needed") or not state.get("generated_sql")) else "validate"

    def after_validate(state: AgentState) -> str:
        if not state.get("validation_error"):
            return "execute"
        return "generate" if state.get("repair_attempts", 0) <= deps.max_repairs else "finish"

    graph = StateGraph(AgentState)
    graph.add_node("generate", generate)
    graph.add_node("validate", validate)
    graph.add_node("execute", execute)
    graph.add_node("finish", finish)
    graph.set_entry_point("generate")
    graph.add_conditional_edges("generate", after_generate, {"validate": "validate", "finish": "finish"})
    graph.add_conditional_edges("validate", after_validate,
                                {"execute": "execute", "generate": "generate", "finish": "finish"})
    def after_execute(state):
        return "generate" if state.get("validation_error") and state.get("repair_attempts",0) <= deps.max_repairs else "finish"
    graph.add_conditional_edges("execute", after_execute, {"generate":"generate","finish":"finish"})
    graph.add_edge("finish", END)
    return graph.compile()


def run_agent(deps: AgentDeps, question: str) -> AgentState:
    return build_graph(deps).invoke({"question": question, "repair_attempts": 0})
