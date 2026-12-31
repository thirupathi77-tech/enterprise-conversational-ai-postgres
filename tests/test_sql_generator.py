from pathlib import Path

from app.agent.sql_generator import compact_catalog, generate_sql

CATALOG = {"tables": [{"schema": "collections", "name": "accounts", "kind": "table",
    "columns": [{"name": "account_id"}, {"name": "account_status"}, {"name": "email", "sensitive_flag": True}]}]}
GLOSSARY = Path(__file__).resolve().parents[1] / "catalog" / "business_glossary.yaml"


class FakeClient:
    def __init__(self, result): self.result = result; self.prompt = ""
    def chat_json(self, system, user, schema):
        self.prompt = user
        assert schema["required"] == ["sql", "tables_used", "clarification_needed"]
        return self.result


def test_compact_catalog_hides_sensitive():
    text = compact_catalog(CATALOG)
    assert "collections.accounts(account_id, account_status)" in text
    assert "email" not in text


def test_generate_sql_uses_glossary_definition():
    client = FakeClient({"sql": "SELECT COUNT(*) FROM collections.accounts WHERE account_status='delinquent'",
                         "tables_used": ["collections.accounts"], "clarification_needed": ""})
    result = generate_sql(client, "How many delinquent accounts?", CATALOG, GLOSSARY)
    assert result.sql.startswith("SELECT COUNT")
    assert "account_status = 'delinquent'" in client.prompt


def test_non_select_blocked():
    client = FakeClient({"sql": "DELETE FROM collections.accounts", "tables_used": [], "clarification_needed": ""})
    result = generate_sql(client, "delete accounts", CATALOG, GLOSSARY)
    assert result.sql == "" and "blocked" in result.clarification_needed
