# Run and update (no zip downloads)

One-time: put this project in a private GitHub repo and clone it.
After that, updates are one command:

```bash
bash scripts/update.sh
bash scripts/run_local.sh
```

`run_local.sh` starts FastAPI (8000) and Streamlit (8501) together;
Ctrl+C stops both. `.env`, `.venv`, and `catalog/schema_catalog.json`
are git-ignored and never overwritten by updates.
