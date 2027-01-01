import logging
import os
import signal
import threading

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter()


@router.get("/health")
def health(request: Request) -> dict:
    settings = request.app.state.settings
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env}


@router.get("/ready")
def ready(request: Request) -> dict:
    # Phase 1: configuration readiness only.
    # Phase 2 adds source/app DB checks; Phase 4 adds Ollama/model check.
    settings = request.app.state.settings
    return {
        "status": "ready",
        "env": settings.app_env,
        "llm_model": settings.llm_model,
        "approved_schemas": list(settings.approved_schemas),
        "checks": {"config": "ok", "database": "phase-2", "llm": "phase-4"},
    }


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    session_id: str = Field(default="", max_length=64)


@router.post("/ask")
def ask(payload: AskRequest, request: Request) -> dict:
    user_id = request.headers.get("x-user-id", "")
    if os.getenv("APP_ENV") == "org" and not user_id:
        raise HTTPException(status_code=401, detail="SSO login required")
    user_id = user_id or "local-user"
    # Import here so /health works even before DB/LLM env is configured.
    from app.agent.service import ask as run_ask
    try:
        return run_ask(payload.question, payload.session_id, user_id=user_id)
    except Exception as exc:  # never leak a bare 500 to the UI
        logging.getLogger(__name__).exception("ask failed")
        return {"status": "blocked", "answer": f"Could not answer: {type(exc).__name__}: {exc}",
                "rows": [], "generated_sql": "", "validated_sql": "",
                "tables_used": [], "clarification_needed": "", "truncated": False}


@router.post("/shutdown")
def shutdown(request: Request) -> dict:
    """Local-only shutdown for the POC UI button. Never enable on org network."""
    host = request.client.host if request.client else ""
    if host not in {"127.0.0.1", "::1", "localhost"}:
        raise HTTPException(status_code=403, detail="Shutdown is local-only")
    threading.Timer(0.5, lambda: os.kill(os.getpid(), signal.SIGTERM)).start()
    return {"status": "shutting_down"}
