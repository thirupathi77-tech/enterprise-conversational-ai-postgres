#!/usr/bin/env bash
# Start FastAPI + Streamlit together. Closing either (UI Shutdown button,
# Ctrl+C, or crash) stops both. No manual port killing.
set -e
cd "$(dirname "$0")/.."
source .venv/bin/activate
# Start Ollama if not running (local LLM server on 11434)
if ! curl -s http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  if command -v ollama >/dev/null 2>&1; then
    echo "Starting Ollama..."
    ollama serve >/tmp/ollama.log 2>&1 &
    sleep 3
  else
    echo "WARNING: Ollama not found. Install from ollama.com, then: ollama pull qwen3:4b"
  fi
fi
# Clear stale local servers from earlier manual starts
for port in 8000 8501; do
  pids=$(lsof -ti:$port 2>/dev/null || true)
  [ -n "$pids" ] && kill $pids 2>/dev/null || true
done
sleep 1
uvicorn app.main:app --app-dir src --host 127.0.0.1 --port 8000 &
API_PID=$!
streamlit run ui/streamlit_app.py --server.address 127.0.0.1 --server.port 8501 &
UI_PID=$!
cleanup() { kill $API_PID $UI_PID 2>/dev/null || true; }
trap cleanup EXIT INT TERM
echo "API: http://127.0.0.1:8000/health   UI: http://127.0.0.1:8501"
echo "Use the UI 'Shutdown app' button or Ctrl+C to stop both."
wait -n $API_PID $UI_PID 2>/dev/null || wait $API_PID $UI_PID
