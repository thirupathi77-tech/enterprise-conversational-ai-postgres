"""Environment-specific configuration.

Same codebase for personal PC (`local`) and organization on-premises (`org`).
In `org`, secrets must come from the environment/vault: no defaults are allowed.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field


class ConfigError(ValueError):
    pass


def _get(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    return value if value not in (None, "") else default


@dataclass(frozen=True)
class Settings:
    app_env: str = "local"
    app_name: str = "enterprise-conversational-ai-postgres"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    log_level: str = "INFO"
    source_database_url: str = field(default="", repr=False)
    app_database_url: str = field(default="", repr=False)
    ollama_base_url: str = "http://127.0.0.1:11434"
    llm_model: str = "qwen3:4b"
    embedding_model: str = "nomic-embed-text"
    query_timeout_seconds: int = 20
    max_result_rows: int = 500
    max_sql_repair_attempts: int = 2
    approved_schemas: tuple[str, ...] = ("collections",)

    @classmethod
    def from_env(cls) -> Settings:
        app_env = (_get("APP_ENV", "local") or "local").lower()
        if app_env not in {"local", "org"}:
            raise ConfigError("APP_ENV must be 'local' or 'org'")

        local_defaults = {
            "SOURCE_DATABASE_URL": "postgresql+psycopg://app_readonly:change-me-local-only@127.0.0.1:5433/banking_synthetic",
            "APP_DATABASE_URL": "postgresql+psycopg://app_user:change-me-local-only@127.0.0.1:5434/agent_app",
        }
        values: dict[str, str] = {}
        for name, local_default in local_defaults.items():
            value = _get(name, local_default if app_env == "local" else None)
            if not value:
                raise ConfigError(f"{name} is required in APP_ENV=org (use vault-managed secrets)")
            if app_env == "org" and "change-me" in value:
                raise ConfigError(f"{name} still contains a placeholder secret")
            values[name] = value

        schemas = tuple(
            s.strip() for s in (_get("APPROVED_SCHEMAS", "collections") or "").split(",") if s.strip()
        )
        if not schemas:
            raise ConfigError("APPROVED_SCHEMAS must list at least one approved schema")

        settings = cls(
            app_env=app_env,
            app_name=_get("APP_NAME", cls.app_name) or cls.app_name,
            api_host=_get("API_HOST", cls.api_host) or cls.api_host,
            api_port=int(_get("API_PORT", str(cls.api_port)) or cls.api_port),
            log_level=(_get("LOG_LEVEL", cls.log_level) or cls.log_level).upper(),
            source_database_url=values["SOURCE_DATABASE_URL"],
            app_database_url=values["APP_DATABASE_URL"],
            ollama_base_url=_get("OLLAMA_BASE_URL", cls.ollama_base_url) or cls.ollama_base_url,
            llm_model=_get("LLM_MODEL", cls.llm_model) or cls.llm_model,
            embedding_model=_get("EMBEDDING_MODEL", cls.embedding_model) or cls.embedding_model,
            query_timeout_seconds=int(_get("QUERY_TIMEOUT_SECONDS", "20") or 20),
            max_result_rows=int(_get("MAX_RESULT_ROWS", "500") or 500),
            max_sql_repair_attempts=int(_get("MAX_SQL_REPAIR_ATTEMPTS", "2") or 2),
            approved_schemas=schemas,
        )
        if settings.query_timeout_seconds <= 0 or settings.max_result_rows <= 0:
            raise ConfigError("QUERY_TIMEOUT_SECONDS and MAX_RESULT_ROWS must be positive")
        return settings
