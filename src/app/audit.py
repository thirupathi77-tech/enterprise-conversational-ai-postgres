from __future__ import annotations
import hashlib, os, re
from sqlalchemy import text
from app.db.engine import make_engine
def _redact(sql):
    return re.sub(r"'[^']*'", "'?'", sql or "")[:2000]
def log_audit(question, session_id, result, latency_ms, user_id="local-user"):
    if os.getenv("AUDIT_LOG","1") in {"0","false"} or not os.getenv("APP_DATABASE_URL"): return
    try:
        engine=make_engine(os.environ["APP_DATABASE_URL"])
        with engine.begin() as c:
            c.execute(text("""CREATE TABLE IF NOT EXISTS query_audit(audit_id BIGSERIAL PRIMARY KEY,session_id TEXT,user_id TEXT NOT NULL DEFAULT 'local-user',question_hash TEXT,generated_sql_redacted TEXT,tables_touched TEXT[],row_count INTEGER,latency_ms INTEGER,status TEXT NOT NULL,created_at TIMESTAMPTZ NOT NULL DEFAULT now())"""))
            c.execute(text("INSERT INTO query_audit(session_id,user_id,question_hash,generated_sql_redacted,tables_touched,row_count,latency_ms,status) VALUES(:s,:u,:h,:sql,:t,:r,:l,:st)"),
              {"s":session_id or None,"u":user_id,"h":hashlib.sha256(question.encode()).hexdigest(),"sql":_redact(result.get("validated_sql") or result.get("generated_sql") or ""),"t":result.get("tables_used") or [],"r":len(result.get("rows") or []),"l":int(latency_ms),"st":result.get("status","unknown")})
    except Exception: pass
