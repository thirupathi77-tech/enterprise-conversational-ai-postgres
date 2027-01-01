"""Phase 6: SQLGlot validation before any execution.

Defense in depth with Phase 2 read-only transaction/timeout/row cap and
database roles/views where supported. Only one SELECT/WITH...SELECT on
approved catalog tables/columns may pass. Sensitive-flagged columns blocked.
LIMIT is forced/capped. Dangerous functions blocked.
"""
from __future__ import annotations

from dataclasses import dataclass

import re

import sqlglot
from sqlglot import exp

BLOCKED_FUNCTIONS = {"pg_sleep", "dblink", "pg_read_file", "pg_ls_dir", "lo_export", "copy",
                     "pg_terminate_backend", "pg_cancel_backend", "set_config", "current_setting"}
BLOCKED_NODES = (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter,
                 exp.TruncateTable, exp.Command, exp.Into)


class SQLValidationError(ValueError):
    pass


@dataclass
class ValidatedSQL:
    sql: str
    tables_used: list[str]


def _catalog_maps(catalog: dict):
    tables, columns, sensitive = {}, {}, set()
    for t in catalog.get("tables", []):
        key = f"{t['schema']}.{t['name']}".lower()
        tables[key] = key
        columns[key] = {c["name"].lower() for c in t["columns"]}
        sensitive |= {c["name"].lower() for c in t["columns"] if c.get("sensitive_flag")}
    return tables, columns, sensitive


def validate_sql(sql: str, catalog: dict, *, max_rows: int = 500) -> ValidatedSQL:
    if not sql or not sql.strip():
        raise SQLValidationError("Empty SQL")
    # Small models sometimes emit LIMIT 50:00; normalize, cap still enforced below.
    sql = re.sub(r"(?i)\bLIMIT\s+\d+:\d+\b", f"LIMIT {max_rows}", sql)
    try:
        statements = sqlglot.parse(sql, read="postgres")
    except sqlglot.errors.ParseError as exc:
        raise SQLValidationError(f"SQL parse error: {exc}") from exc
    if len(statements) != 1 or statements[0] is None:
        raise SQLValidationError("Exactly one statement is allowed")
    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.Union)):
        raise SQLValidationError("Only SELECT queries are allowed")
    for node in tree.walk(bfs=False):
        if isinstance(node[0], BLOCKED_NODES):
            raise SQLValidationError(f"Blocked operation: {type(node[0]).__name__}")
    for func in tree.find_all(exp.Func):
        raw = func.sql(dialect="postgres").split("(")[0].strip().lower()
        name = raw.split(".")[-1].strip('"')
        if name in BLOCKED_FUNCTIONS:
            raise SQLValidationError(f"Blocked function: {name}")
    if tree.find(exp.Lateral) or tree.find(exp.UDTF):
        raise SQLValidationError("Table functions / LATERAL are not allowed")
    # SELECT * blocked (COUNT(*) is fine)
    for star in tree.find_all(exp.Star):
        if not isinstance(star.find_ancestor(exp.Count), exp.Count):
            raise SQLValidationError("SELECT * is not allowed; name columns explicitly")

    approved, columns_by_table, sensitive = _catalog_maps(catalog)
    cte_names = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    alias_to_table, tables_used = {}, []
    for table in tree.find_all(exp.Table):
        schema = (table.db or "").lower()
        name = table.name.lower()
        if name in cte_names and not schema:
            continue
        key = f"{schema}.{name}" if schema else name
        if key not in approved:
            raise SQLValidationError(f"Table not approved: {key}")
        tables_used.append(key)
        alias_to_table[(table.alias_or_name or name).lower()] = key
        alias_to_table[name] = key
    if not tables_used:
        raise SQLValidationError("Query must read from an approved table")

    output_aliases = {a.alias_or_name.lower() for a in tree.find_all(exp.Alias) if a.alias_or_name}
    allowed_unqualified = set().union(*(columns_by_table[t] for t in set(tables_used))) | output_aliases
    for col in tree.find_all(exp.Column):
        col_name = col.name.lower()
        if col_name in sensitive:
            raise SQLValidationError(f"Sensitive column blocked: {col_name}")
        qualifier = (col.table or "").lower()
        if qualifier:
            table_key = alias_to_table.get(qualifier)
            if not table_key:
                raise SQLValidationError(f"Unknown table alias: {qualifier} (join that table first; payments alias p needs LEFT JOIN collections.payments AS p ON p.account_id = a.account_id, pre-aggregate payments to avoid balance fan-out)")
            if col_name not in columns_by_table[table_key]:
                raise SQLValidationError(f"Column not in catalog: {qualifier}.{col_name}")
        elif col_name not in allowed_unqualified:
            raise SQLValidationError(f"Column not in catalog: {col_name}")

    # Force / cap LIMIT on the outer query
    limit = tree.args.get("limit")
    if limit is None:
        tree.set("limit", exp.Limit(expression=exp.Literal.number(max_rows)))
    else:
        try:
            value = int(limit.expression.name)
        except Exception:
            raise SQLValidationError("LIMIT must be a plain number") from None
        if value > max_rows:
            tree.set("limit", exp.Limit(expression=exp.Literal.number(max_rows)))
    offset = tree.args.get("offset")
    if offset is not None:
        try:
            if int(offset.expression.name) > 10000:
                raise SQLValidationError("OFFSET too large")
        except SQLValidationError:
            raise
        except Exception:
            raise SQLValidationError("OFFSET must be a plain number") from None
    return ValidatedSQL(tree.sql(dialect="postgres"), sorted(set(tables_used)))
