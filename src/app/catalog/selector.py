"""Pick only relevant tables for the prompt when the catalog is large.

Keyword scoring over table/column names. No LLM, no GPU, milliseconds.
Phase 10 pgvector retrieval replaces/augments this scoring; the contract
(question + catalog -> small catalog) stays the same.
"""
from __future__ import annotations

import re

STOP = {"how","many","much","what","show","list","total","by","the","a","an",
        "of","in","on","for","and","or","is","are","per","each","all"}

def _tokens(text: str) -> set[str]:
    return {t for t in re.split(r"[^a-z0-9]+", text.lower()) if t and t not in STOP}

def select_tables(question: str, catalog: dict, max_tables: int = 8) -> dict:
    tables = catalog.get("tables", [])
    if len(tables) <= max_tables:
        return catalog
    q = _tokens(question)
    scored = []
    for table in tables:
        name_tokens = _tokens(f"{table['schema']} {table['name']}")
        col_tokens = set()
        for col in table["columns"]:
            col_tokens |= _tokens(col["name"])
        score = 3 * len(q & name_tokens) + len(q & col_tokens)
        scored.append((score, table))
    scored.sort(key=lambda item: item[0], reverse=True)
    chosen = [t for score, t in scored[:max_tables] if score > 0] or [t for _, t in scored[:max_tables]]
    return {**catalog, "tables": chosen}
