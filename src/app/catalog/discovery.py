"""Phase 3: discover approved schema metadata into a catalog.

Only schemas listed in APPROVED_SCHEMAS are read. The catalog is the single
source of truth for what the LLM may see/use later. No business row data is
read here -- metadata only.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Engine

# Columns whose names suggest sensitive data are flagged, never auto-approved.
SENSITIVE_HINTS = ("ssn", "social", "password", "secret", "token", "card_number", "account_number", "email", "phone", "dob", "birth")


@dataclass
class Column:
    name: str
    data_type: str
    nullable: bool
    sensitive_flag: bool = False


@dataclass
class Table:
    schema: str
    name: str
    kind: str  # table or view
    columns: list[Column] = field(default_factory=list)
    primary_key: list[str] = field(default_factory=list)
    foreign_keys: list[dict[str, str]] = field(default_factory=list)


def is_sensitive_column(name: str) -> bool:
    lowered = name.lower()
    return any(hint in lowered for hint in SENSITIVE_HINTS)


def discover_catalog(engine: Engine, approved_schemas: tuple[str, ...]) -> dict[str, Any]:
    if not approved_schemas:
        raise ValueError("approved_schemas must not be empty")
    placeholders = ", ".join(f":s{i}" for i in range(len(approved_schemas)))
    params = {f"s{i}": s for i, s in enumerate(approved_schemas)}
    tables: dict[tuple[str, str], Table] = {}
    with engine.connect() as conn, conn.begin():
        conn.execute(text("SET TRANSACTION READ ONLY"))
        rows = conn.execute(text(f"""
                SELECT table_schema, table_name, table_type
                FROM information_schema.tables
                WHERE table_schema IN ({placeholders})
                ORDER BY table_schema, table_name"""), params).fetchall()
        for schema, name, table_type in rows:
            kind = "view" if table_type == "VIEW" else "table"
            tables[(schema, name)] = Table(schema=schema, name=name, kind=kind)
        cols = conn.execute(text(f"""
                SELECT table_schema, table_name, column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_schema IN ({placeholders})
                ORDER BY table_schema, table_name, ordinal_position"""), params).fetchall()
        for schema, name, col, dtype, nullable in cols:
            if (schema, name) in tables:
                tables[(schema, name)].columns.append(Column(
                    name=col, data_type=dtype, nullable=(nullable == "YES"),
                    sensitive_flag=is_sensitive_column(col)))
        pks = conn.execute(text(f"""
                SELECT tc.table_schema, tc.table_name, kcu.column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                  ON tc.constraint_name = kcu.constraint_name
                 AND tc.table_schema = kcu.table_schema
                WHERE tc.constraint_type = 'PRIMARY KEY'
                  AND tc.table_schema IN ({placeholders})
                ORDER BY tc.table_name, kcu.ordinal_position"""), params).fetchall()
        for schema, name, col in pks:
            if (schema, name) in tables:
                tables[(schema, name)].primary_key.append(col)
        fks = conn.execute(text(f"""
                SELECT tc.table_schema, tc.table_name, kcu.column_name,
                       ccu.table_schema, ccu.table_name, ccu.column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                  ON tc.constraint_name = kcu.constraint_name
                 AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage ccu
                  ON ccu.constraint_name = tc.constraint_name
                WHERE tc.constraint_type = 'FOREIGN KEY'
                  AND tc.table_schema IN ({placeholders})"""), params).fetchall()
        for schema, name, col, ref_schema, ref_table, ref_col in fks:
            if (schema, name) in tables:
                tables[(schema, name)].foreign_keys.append({
                    "column": col, "references": f"{ref_schema}.{ref_table}.{ref_col}"})
    return {
        "approved_schemas": list(approved_schemas),
        "tables": [asdict(t) for t in tables.values()],
    }
