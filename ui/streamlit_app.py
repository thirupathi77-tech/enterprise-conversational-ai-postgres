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

st.set_page_config(page_title="Enterprise Data Assistant", page_icon="🏦", layout="wide", initial_sidebar_state="expanded")
st.markdown("""
<style>
/* ALL-TOGETHER-V1 */
footer{visibility:hidden}
.block-container{padding-top:2.6rem;max-width:1180px}
.hero{background:linear-gradient(120deg,#071f38,#14508c 65%,#1b6ca8);color:#fff;padding:16px 26px;border-radius:16px;margin-bottom:12px;box-shadow:0 10px 28px rgba(11,42,74,.22)}
.hero h1{margin:0;font-size:1.85rem}.hero p{margin:7px 0 0;color:#fff;opacity:.92}
.badge{display:inline-block;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.25);color:#fff;padding:4px 11px;border-radius:20px;font-size:.78rem;margin:8px 6px 0 0}
.empty{background:#fff;border:1px dashed #b9cce0;border-radius:14px;padding:14px 20px;max-width:760px;margin:8px auto 16px;text-align:center;color:#10233b}
.empty *{color:#10233b!important}
header[data-testid="stHeader"]{visibility:visible!important;background:transparent!important;border:none!important;min-height:2.8rem!important;z-index:1000000!important}
div[data-testid="stToolbar"]{visibility:visible!important}
div[data-testid="stAppDeployButton"]{display:flex!important;visibility:visible!important;background:#14508c!important;border:1px solid #7db8e8!important;border-radius:999px!important;padding:3px 14px!important;margin-right:8px!important}
div[data-testid="stAppDeployButton"] *{color:#fff!important;fill:#fff!important;font-weight:800!important;font-size:14px!important}
span[data-testid="stMainMenu"]{display:flex!important;visibility:visible!important;background:#14508c!important;border:1px solid #7db8e8!important;border-radius:999px!important;padding:3px 6px!important}
span[data-testid="stMainMenu"] *{color:#fff!important;fill:#fff!important}
button[aria-label="Expand sidebar"],button[aria-label="Open sidebar"],button[data-testid="stExpandSidebarButton"]{display:flex!important;visibility:visible!important;opacity:1!important;position:fixed!important;top:.6rem!important;left:.6rem!important;z-index:1000003!important;background:#0b2a4a!important;color:#fff!important;border-radius:10px!important;padding:10px!important;min-width:42px!important;min-height:42px!important}
button[aria-label="Expand sidebar"] *,button[aria-label="Open sidebar"] *,button[data-testid="stExpandSidebarButton"] *{color:#fff!important;fill:#fff!important}
section[data-testid="stSidebar"],section[data-testid="stSidebar"]>div{background:linear-gradient(180deg,#0b2a4a,#102f4f)!important}
section[data-testid="stSidebar"] h1,section[data-testid="stSidebar"] h2,section[data-testid="stSidebar"] h3,section[data-testid="stSidebar"] p,section[data-testid="stSidebar"] label,section[data-testid="stSidebar"] div[data-testid="stCaptionContainer"] *{color:#eef5fc!important}
section[data-testid="stSidebar"] button{background:rgba(255,255,255,.12)!important;border:1px solid rgba(255,255,255,.35)!important;border-radius:10px!important;text-align:left!important}
section[data-testid="stSidebar"] button:hover{background:rgba(255,255,255,.2)!important;border-color:#7db8e8!important}
section[data-testid="stSidebar"] button *{color:#fff!important}
section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] div.api-online{background:#e8f5ee!important;color:#14532d!important;border:1px solid #9fd3ae!important;padding:10px 14px!important;border-radius:10px!important;font-weight:700!important}
section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] div.api-offline{background:#fdecec!important;color:#7f1d1d!important;border:1px solid #f0a3a3!important;padding:10px 14px!important;border-radius:10px!important;font-weight:700!important}
div[data-testid="stChatMessage"]{background:#fff!important;color:#10233b!important;border:1px solid #dfe8f2;border-radius:16px;padding:8px 14px;margin-bottom:12px}
div[data-testid="stChatMessage"] p,div[data-testid="stChatMessage"] li,div[data-testid="stChatMessage"] span{color:#10233b!important}
div[data-testid="stChatMessage"] div[data-testid="stAlert"],div[data-testid="stChatMessage"] div[data-testid="stAlert"]>div{background:#eaf2fb!important;border:1px solid #9dbfdd!important}
div[data-testid="stChatMessage"] div[data-testid="stAlert"] p,div[data-testid="stChatMessage"] div[data-testid="stAlert"] span{color:#0b2a4a!important}
div[data-testid="stMetric"]{background:#fff!important;border:1px solid #d9e4f0;padding:13px 15px;border-radius:14px}
div[data-testid="stMetricLabel"] p{color:#425b76!important;font-weight:600!important}
div[data-testid="stMetricValue"],div[data-testid="stMetricValue"] div{color:#0b2a4a!important;font-size:1.25rem}
div[data-testid="stDataFrame"]{background:#fff!important;border:1px solid #d9e4f0;border-radius:12px;overflow:hidden}
div[data-testid="stDownloadButton"] button{background:#14508c!important;border:none!important;border-radius:10px!important;font-weight:700!important}
div[data-testid="stDownloadButton"] button *{color:#fff!important}
div[data-testid="stExpander"] details{background:#f2f7fc!important;border:1px solid #c9d9ea!important;border-radius:12px!important}
div[data-testid="stExpander"] summary{background:#eaf2fb!important}
div[data-testid="stExpander"] summary *{color:#0b2a4a!important;font-weight:600!important}
div[data-testid="stChatMessage"] div[data-testid="stCode"],div[data-testid="stCode"] pre,div[data-testid="stCode"] code{background:#0b1f33!important;color:#e6f0fa!important}
div[data-testid="stChatMessage"] div[data-testid="stCode"] span{color:#e6f0fa!important}
div[data-testid="stCode"] .token.keyword{color:#7dd3fc!important;font-weight:700!important}
div[data-testid="stCode"] .token.string{color:#86efac!important}
div[data-testid="stCode"] .token.number{color:#fdba74!important}
div[data-testid="stCode"] .token.function{color:#f0abfc!important}
div[data-testid="stCode"] .token.operator,div[data-testid="stCode"] .token.punctuation{color:#cbd5e1!important}
div[data-testid="stChatInput"]{margin-bottom:18px!important}
</style>
<div class="hero"><h1>🏦 Enterprise Data Assistant</h1>
<p>Ask questions in plain English. Answers come from approved PostgreSQL data through validated, read-only SQL.</p>
<p><span class="badge">✓ Read-only</span><span class="badge">✓ SQL validated</span><span class="badge">✓ Local LLM</span><span class="badge">✓ Audit-ready</span><span class="badge">⏱ Idle shutdown 5 min</span></p></div>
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
        st.markdown('<div class="api-online">● API online</div>',unsafe_allow_html=True)
    else:
        st.markdown('<div class="api-offline">● API offline</div>',unsafe_allow_html=True)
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
        import base64
        b64 = base64.b64encode(buf.getvalue().encode()).decode()
        st.markdown(f'<a href="data:text/csv;base64,{b64}" download="query-results-{idx}.csv">⬇ Download results (CSV)</a>', unsafe_allow_html=True)
    if r.get("truncated"):
        st.caption("Results truncated at the row limit.")
    with st.expander("Query details — validated SQL and tables"):
        st.caption("Tables: " + (", ".join(r.get("tables_used") or []) or "-"))
        st.code(format_sql(r.get("validated_sql") or r.get("generated_sql") or ""), language="sql")

if not st.session_state.history:
    st.markdown('<div class="empty-state empty"><b>Start with a collections question</b><br>Try an example on the left, or ask below. Follow-ups like “only Illinois” work in this session.</div>', unsafe_allow_html=True)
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
                result = {"status": "blocked", "answer": "Sorry, something went wrong. Please try again or ask a collections question.", "rows": [],
                          "tables_used": [], "validated_sql": "", "generated_sql": ""}
        item = {"question": question, "result": result, "seconds": time.time() - start}
        render_result(item, len(st.session_state.history))
    st.session_state.history.append(item)
