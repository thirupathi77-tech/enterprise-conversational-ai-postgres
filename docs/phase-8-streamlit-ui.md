# Phase 8: Streamlit chat UI

UI talks only to FastAPI `/ask`. Shows answer, result table,
validated SQL, and tables used. Chat history in browser session only
(persistent conversational memory is Phase 9).

Run (FastAPI already running on port 8000, second Terminal tab):
```bash
source .venv/bin/activate
pip install 'streamlit>=1.37,<2.0'
streamlit run ui/streamlit_app.py --server.address 127.0.0.1 --server.port 8501
```
Open http://127.0.0.1:8501
