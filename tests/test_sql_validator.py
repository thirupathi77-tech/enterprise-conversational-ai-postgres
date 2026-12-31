import pytest

from app.security.sql_validator import SQLValidationError, validate_sql

CATALOG = {"tables": [
    {"schema": "collections", "name": "accounts", "columns": [
        {"name": "account_id"}, {"name": "customer_id"}, {"name": "account_status"},
        {"name": "current_balance"}, {"name": "email", "sensitive_flag": True}]},
    {"schema": "collections", "name": "customers", "columns": [
        {"name": "customer_id"}, {"name": "state_code"}]},
]}


def test_valid_count_gets_limit():
    v = validate_sql("SELECT COUNT(*) AS n FROM collections.accounts WHERE account_status='delinquent'", CATALOG)
    assert v.tables_used == ["collections.accounts"] and "LIMIT 500" in v.sql


def test_grouped_balance_valid():
    sql = ("SELECT a.account_status, SUM(a.current_balance) AS total_balance "
           "FROM collections.accounts a JOIN collections.customers c ON c.customer_id=a.customer_id "
           "GROUP BY a.account_status")
    assert "LIMIT 500" in validate_sql(sql, CATALOG).sql


@pytest.mark.parametrize("sql", [
    "DELETE FROM collections.accounts",
    "SELECT * FROM collections.accounts",
    "SELECT account_id FROM collections.accounts; DROP TABLE collections.accounts",
    "SELECT account_id FROM hr.employees",
    "SELECT email FROM collections.accounts",
    "SELECT made_up_column FROM collections.accounts",
    "SELECT pg_sleep(5) FROM collections.accounts",
    "UPDATE collections.accounts SET current_balance=0",
])
def test_blocked(sql):
    with pytest.raises(SQLValidationError):
        validate_sql(sql, CATALOG)


def test_limit_capped():
    assert "LIMIT 500" in validate_sql("SELECT account_id FROM collections.accounts LIMIT 9999", CATALOG).sql


@pytest.mark.parametrize("sql", [
    "SELECT pg_catalog.pg_sleep(5) FROM collections.accounts",
    "SELECT set_config('statement_timeout','0',false) FROM collections.accounts",
    "SELECT account_id FROM collections.accounts OFFSET 999999",
])
def test_blocked_hardening(sql):
    with pytest.raises(SQLValidationError):
        validate_sql(sql, CATALOG)


def test_limit_colon_typo_normalized():
    out = validate_sql("SELECT account_status FROM collections.accounts LIMIT 50:00", CATALOG)
    assert out.sql.endswith("LIMIT 500")
