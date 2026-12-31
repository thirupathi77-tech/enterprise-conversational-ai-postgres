# Phase 4: Ollama on an 8 GB MacBook

Model choice: `qwen3:4b` first (about 2.5 GB download, Apache 2.0).
`qwen2.5-coder:7b` (about 4.7 GB) is stronger for SQL but tight on 8 GB;
try it later with other apps closed and short context if 4B quality is weak.
Organization/on-prem sizing remains 14B-class on a proper server.

Install Ollama (choose one):
- Download the macOS app from ollama.com, open it once.
- Or: `brew install ollama` then `ollama serve` in a terminal.

Pull and test:
```bash
ollama pull qwen3:4b
ollama list
```
Set in `.env`: `LLM_MODEL=qwen3:4b`
Then in the project venv:
```bash
python scripts/test_llm.py
```
Expected: model list, one SELECT query, latency, `llm smoke test passed`.

## Low-memory profile (about 3 GB cap)

`ollama ps` showed 3.2 GB at 4096 context. The client now defaults to
2048 context, 128 output tokens, and `keep_alive=30s`, so the model unloads
and frees RAM shortly after answering. GPU use during generation is normal
and brief; 100% GPU is the efficient path on Apple Silicon and avoids heavy
CPU load. If `ollama ps` still shows above 3.0 GB, switch to `qwen3:1.7b`
(smaller, weaker SQL) or unload manually: `ollama stop qwen3:4b`.
