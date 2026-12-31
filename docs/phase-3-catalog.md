# Phase 3: Schema discovery and catalog

Run on MacBook (venv active):
```bash
python scripts/discover_catalog.py
cat catalog/schema_catalog.json
```
Expected: collections.customers, collections.accounts, collections.payments
with columns, primary keys, and foreign keys. Metadata only, no row data.

Then review `catalog/business_glossary.yaml`. Business definitions, joins, and
example question/SQL pairs live there and will guide Text-to-SQL in Phase 5.
