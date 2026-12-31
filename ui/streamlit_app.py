"""Enterprise-style Streamlit UI. Talks only to FastAPI, never DB/Ollama."""
from __future__ import annotations
import csv, io, os, signal, time, uuid
import httpx
import streamlit as st

API = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

def format_sql(sql: str) -> str:
    """Pretty multi-line SQL for display; executed SQL is unchanged."""
    if not sql:
        return "-"
    try:
        import sqlglot
        return sqlglot.transpile(sql, read="postgres", write="postgres", pretty=True)[0]
    except Exception:
        return sql
EXAMPLES = [
    "How many delinquent accounts?",
    "Total current balance by account status",
    "How many delinquent accounts by state?",
    "Total payments by channel",
    "By state and days past due bucket 30-89 and 90 plus, show delinquent and charged off account count, total balance and total payments",
]

st.set_page_config(page_title="Enterprise Data Assistant", page_icon="🏦", layout="wide")
st.markdown("""
<style>
.block-container{padding-top:1.2rem;max-width:1200px}
.hero{background:linear-gradient(120deg,#0b2a4a,#14508c);color:#fff;padding:22px 26px;border-radius:14px;margin-bottom:14px}
.hero h1{margin:0;font-size:1.7rem}.hero p{margin:6px 0 0;opacity:.88}
.badge{display:inline-block;background:rgba(255,255,255,.16);padding:3px 10px;border-radius:20px;font-size:.78rem;margin-right:6px}
div[data-testid="stMetric"]{background:rgba(127,127,127,.08);border:1px solid rgba(127,127,127,.22);padding:12px;border-radius:12px}
</style>
<div class="hero"><h1>🏦 Enterprise Data Assistant</h1>
<p>Ask questions in plain English. Answers come from approved PostgreSQL data through validated, read-only SQL.</p>
<p><span class="badge">Read-only</span><span class="badge">SQL validated</span><span class="badge">Local LLM</span><span class="badge">Audit-ready</span></p></div>
""", unsafe_allow_html=True)

if "history" not in st.session_state:
    st.session_state.history = []
if "session_id" not in st.session_state:
    st.session_state.session_id = uuid.uuid4().hex
if "pending" not in st.session_state:
    st.session_state.pending = ""

def api_ok() -> bool:
    try:
        return httpx.get(f"{API}/health", timeout=3).status_code == 200
    except Exception:
        return False

with st.sidebar:
    st.subheader("System status")
    ok = api_ok()
    if ok:
        st.success("● API online")
    else:
        st.error("● API offline")
    st.caption("Model: qwen3:4b (local Ollama)\n\nData: approved PostgreSQL schemas\n\nAccess: read-only, validated SELECT only")
    st.divider()
    st.subheader("Try a question")
    for ex in EXAMPLES:
        if st.button(ex, use_container_width=True):
            st.session_state.pending = ex
    if st.session_state.history:
        st.divider()
        st.subheader("Recent questions")
        for idx, item in enumerate(reversed(st.session_state.history[-10:])):
            if st.button(item["question"], key=f"recent-{idx}", use_container_width=True):
                st.session_state.pending = item["question"]
    st.divider()
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.history = []
        st.session_state.session_id = uuid.uuid4().hex
        st.rerun()
    if st.button("⏻ Shutdown app", use_container_width=True):
        try:
            httpx.post(f"{API}/shutdown", timeout=3)
        except Exception:
            pass
        st.warning("Shutting down API and UI...")
        os.kill(os.getpid(), signal.SIGTERM)

def render_result(item: dict, idx: int = 0) -> None:
    r = item["result"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Status", r.get("status", "-"))
    c2.metric("Rows returned", len(r.get("rows") or []))
    c3.metric("Tables used", len(r.get("tables_used") or []))
    c4.metric("Response time", f"{item['seconds']:.1f}s")
    if r.get("clarification_needed"):
        st.info(r["clarification_needed"])
    elif r.get("status") != "ok":
        st.error(r.get("answer") or "Could not answer.")
    else:
        st.markdown(f"**Answer:** {r.get('answer','')}")
    rows = r.get("rows") or []
    if rows:
        st.dataframe(rows, use_container_width=True, hide_index=True)
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader(); writer.writerows(rows)
        st.download_button("⬇ Download results (CSV)", buf.getvalue(),
                           file_name="query-results.csv", mime="text/csv", key=f"csv-{idx}")
    if r.get("truncated"):
        st.caption("Results truncated at the row limit.")
    with st.expander("Query details — validated SQL and tables"):
        st.caption("Tables: " + (", ".join(r.get("tables_used") or []) or "-"))
        st.code(format_sql(r.get("validated_sql") or r.get("generated_sql") or ""), language="sql")

for idx, item in enumerate(st.session_state.history):
    with st.chat_message("user"):
        st.markdown(item["question"])
    with st.chat_message("assistant"):
        render_result(item, idx)

question = st.chat_input("Ask about accounts, customers, or payments...") or st.session_state.pending
st.session_state.pending = ""
if question:
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        start = time.time()
        with st.spinner("Generating and validating SQL..."):
            try:
                resp = httpx.post(f"{API}/ask", json={"question": question, "session_id": st.session_state.session_id}, timeout=180)
                resp.raise_for_status()
                result = resp.json()
            except Exception as exc:
                result = {"status": "blocked", "answer": f"API error: {exc}", "rows": [],
                          "tables_used": [], "validated_sql": "", "generated_sql": ""}
        item = {"question": question, "result": result, "seconds": time.time() - start}
        render_result(item, len(st.session_state.history))
    st.session_state.history.append(item)
