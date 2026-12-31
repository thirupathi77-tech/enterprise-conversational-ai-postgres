# Phase 6: Validation + safe execution

Generated SQL never executes directly. SQLGlot validator enforces:
one SELECT/WITH statement, approved catalog tables/columns only,
sensitive columns blocked, SELECT * blocked, DML/DDL blocked,
dangerous functions blocked, LIMIT forced/capped at 500.
Then Phase 2 read-only transaction + statement timeout + row cap execute it.

Run:
```bash
pip install 'sqlglot>=25,<27'
python scripts/ask.py "How many delinquent accounts?"
python scripts/ask.py "Total current balance by account status"
```
Expected on synthetic data: delinquent count 1; balances grouped by
charged_off/current/delinquent.
