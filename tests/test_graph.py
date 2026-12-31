from dataclasses import dataclass
from pathlib import Path

from app.agent.graph import AgentDeps, explain, run_agent

CATALOG = {"tables": [{"schema": "collections", "name": "accounts", "columns": [
    {"name": "account_id"}, {"name": "account_status"}, {"name": "current_balance"}]}]}
GLOSSARY = Path(__file__).resolve().parents[1] / "catalog" / "business_glossary.yaml"


@dataclass
class FakeResult:
    rows: list
    truncated: bool = False


class FakeClient:
    def __init__(self, results): self.results = list(results)
    def chat_json(self, system, user, schema): return self.results.pop(0)


def deps(client, rows):
    return AgentDeps(client=client, catalog=CATALOG, glossary_path=GLOSSARY,
                     execute=lambda sql: FakeResult(rows))


def test_happy_path():
    client = FakeClient([{"sql": "SELECT COUNT(*) AS delinquent_accounts FROM collections.accounts "
                                 "WHERE account_status='delinquent'",
                          "tables_used": ["collections.accounts"], "clarification_needed": ""}])
    state = run_agent(deps(client, [{"delinquent_accounts": 1}]), "How many delinquent accounts?")
    assert state["status"] == "ok" and state["answer"] == "delinquent accounts: 1"
    assert "LIMIT 500" in state["validated_sql"]


def test_repair_once_after_validation_failure():
    client = FakeClient([
        {"sql": "SELECT * FROM collections.accounts", "tables_used": [], "clarification_needed": ""},
        {"sql": "SELECT account_id FROM collections.accounts", "tables_used": [], "clarification_needed": ""},
    ])
    state = run_agent(deps(client, [{"account_id": 1}]), "List accounts")
    assert state["status"] == "ok" and state["repair_attempts"] == 1


def test_clarification_executes_nothing():
    client = FakeClient([{"sql": "", "tables_used": [], "clarification_needed": "Which status?"}])
    state = run_agent(deps(client, []), "Show accounts")
    assert state["status"] == "clarification_needed" and state["rows"] == []


def test_explain_grouped():
    rows = [{"account_status": "delinquent", "total_balance": 2450.0}]
    assert "delinquent" in explain(rows, False)


def test_dates_serialized():
    from datetime import date
    client = FakeClient([{"sql": "SELECT account_id, opened_at FROM collections.accounts",
                          "tables_used": [], "clarification_needed": ""}])
    # opened_at not in mini catalog: use account_id only path instead
    client = FakeClient([{"sql": "SELECT account_id FROM collections.accounts",
                          "tables_used": [], "clarification_needed": ""}])
    state = run_agent(deps(client, [{"account_id": 101, "opened_at": date(2024, 2, 1)}]), "accounts")
    assert state["rows"][0]["opened_at"] == "2024-02-01"
