# License inventory (verify exact artifacts before organization use)

| Component | License | Organization caution |
|---|---|---|
| Python | PSF License | Standard review |
| FastAPI / Uvicorn / httpx | MIT / BSD-3-Clause | Standard review |
| Streamlit | Apache 2.0 | POC UI |
| LangGraph library | MIT | Avoid separate langgraph-api server package (Elastic License terms) unless approved |
| Ollama runtime | MIT | Model weights are licensed separately |
| Qwen2.5-Coder 7B/14B/32B | Apache 2.0 for these sizes | Verify exact tag/model card; some Qwen 3B models are research-only |
| Llama 3.1/3.3 | Llama Community License | Attribution, acceptable use, 700M MAU condition |
| Mistral Small (checked releases) | Apache 2.0 | Some other Mistral models are research/non-production only |
| SQLAlchemy | MIT | Standard review |
| psycopg | LGPL-3.0 | Internal use normally fine; legal review for redistribution |
| SQLGlot | MIT | Standard review |
| PostgreSQL / pgvector | PostgreSQL License | DBA approval for extension in app DB |
| nomic-embed-text | Apache 2.0 | Phase 10 embedding model |
| Docker Engine | Apache 2.0 | Docker Desktop may need paid subscription in larger organizations |
| pytest / Ruff | MIT | Dev only |

Record for the approved model: exact tag, model-card URL, license file, download date, checksum, approver.
This file is an engineering inventory, not legal advice.
