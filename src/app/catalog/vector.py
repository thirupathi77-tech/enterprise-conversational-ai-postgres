"""Phase 10: pgvector semantic retrieval over metadata only. Never data rows."""
from __future__ import annotations
import yaml
from sqlalchemy import text
def metadata_docs(catalog, glossary_path):
    docs=[]
    for t in catalog.get("tables",[]):
        cols=[c["name"] for c in t["columns"] if not c.get("sensitive_flag")]
        name=f"{t['schema']}.{t['name']}"
        docs.append({"kind":"table","ref":name,"content":f"Table {name} columns: {', '.join(cols)}"})
    data=yaml.safe_load(glossary_path.read_text(encoding="utf-8")) or {}
    for term,info in data.get("terms",{}).items():
        docs.append({"kind":"term","ref":info.get("table",""),"content":f"{term}: {info.get('definition','')}"})
    for ex in data.get("example_questions",[]):
        docs.append({"kind":"example","ref":"","content":f"Example question: {ex['question']} SQL: {' '.join(ex['sql'].split())}"})
    return docs
def _vec(v): return "["+",".join(str(float(x)) for x in v)+"]"
def ensure_table(engine):
    with engine.begin() as c:
        c.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        c.execute(text("CREATE TABLE IF NOT EXISTS metadata_embeddings(id BIGSERIAL PRIMARY KEY,kind TEXT NOT NULL,ref TEXT NOT NULL,content TEXT NOT NULL,embedding vector(768) NOT NULL,UNIQUE(kind,ref,content))"))
        c.execute(text("CREATE INDEX IF NOT EXISTS metadata_embeddings_hnsw ON metadata_embeddings USING hnsw (embedding vector_cosine_ops)"))
def index_metadata(engine,embedder,catalog,glossary_path):
    ensure_table(engine); docs=metadata_docs(catalog,glossary_path)
    with engine.begin() as c:
        c.execute(text("DELETE FROM metadata_embeddings"))
        for d in docs:
            c.execute(text("INSERT INTO metadata_embeddings(kind,ref,content,embedding) VALUES(:k,:r,:c,CAST(:e AS vector))"),{"k":d["kind"],"r":d["ref"],"c":d["content"],"e":_vec(embedder(d["content"]))})
    return len(docs)
def search_tables(engine,embedder,question,catalog,max_tables=8):
    try:
        with engine.connect() as c:
            rows=c.execute(text("SELECT ref FROM metadata_embeddings ORDER BY embedding <=> CAST(:e AS vector) LIMIT 20"),{"e":_vec(embedder(question))}).mappings().all()
    except Exception:
        return None
    by={f"{t['schema']}.{t['name']}":t for t in catalog.get("tables",[])}; chosen=[]
    for r in rows:
        if r["ref"] in by and by[r["ref"]] not in chosen: chosen.append(by[r["ref"]])
        if len(chosen)>=max_tables: break
    return {**catalog,"tables":chosen} if chosen else None
