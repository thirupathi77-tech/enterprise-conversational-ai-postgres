# Phase 5: Natural language to SQL (generation only)

Phase 4 smoke test showed the 4B model rambling instead of returning SQL.
Fix: structured JSON output (Ollama `format` schema), `/no_think`,
compact catalog prompt (sensitive columns hidden), business glossary
definitions, and one example question/SQL pair. Fits 2048 context.

Run:
```bash
python scripts/ask_sql.py "How many delinquent accounts?"
python scripts/ask_sql.py "Total current balance by account status"
```
Generated SQL is printed, never executed. Phase 6 adds SQLGlot validation
before any execution.
