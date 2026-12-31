# Phase 7: LangGraph orchestration + FastAPI /ask

Graph: generate -> validate -> execute -> explain.
Validation failure repairs once with the error as feedback.
Clarification ends without execution. Explanation is deterministic,
no second LLM call (RAM/time saving on 8 GB).

Run API (venv active):
```bash
pip install 'langgraph>=0.2,<2.0'
uvicorn app.main:app --app-dir src --host 127.0.0.1 --port 8000
```
In a second Terminal tab:
```bash
curl -s http://127.0.0.1:8000/health
curl -s -X POST http://127.0.0.1:8000/ask -H 'Content-Type: application/json' \
  -d '{"question":"How many delinquent accounts?"}'
```
