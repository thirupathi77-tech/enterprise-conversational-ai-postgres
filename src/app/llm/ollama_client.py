"""Phase 4: Ollama local LLM client.

No cloud LLM APIs. The client talks only to the configured Ollama base URL
(localhost on a personal MacBook, internal server on-premises).
Low-memory profile for an 8 GB MacBook (user cap: about 3 GB):
2048 context, capped output, temperature 0, and short keep-alive so the
model unloads and frees RAM soon after each answer.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

import httpx


class LLMError(RuntimeError):
    pass


@dataclass
class OllamaClient:
    base_url: str = "http://127.0.0.1:11434"
    model: str = "qwen3:4b"
    timeout_seconds: float = 120.0
    num_ctx: int = 2048
    num_predict: int = 384
    keep_alive: str = "30s"
    transport: httpx.BaseTransport | None = None  # for tests

    def _client(self) -> httpx.Client:
        return httpx.Client(base_url=self.base_url, timeout=self.timeout_seconds, transport=self.transport)

    def health(self) -> list[str]:
        """Return locally available model names."""
        try:
            with self._client() as client:
                response = client.get("/api/tags")
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise LLMError(f"Ollama not reachable at {self.base_url}. Is Ollama running? ({exc})") from exc
        return [m.get("name", "") for m in response.json().get("models", [])]

    def chat(self, system: str, user: str, *, temperature: float = 0.0, json_schema: dict | None = None) -> str:
        payload = {
            "model": self.model,
            "stream": False,
            "think": False,
            "keep_alive": self.keep_alive,
            **({"format": json_schema} if json_schema else {}),
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "options": {
                "temperature": temperature,
                "num_ctx": self.num_ctx,
                "num_predict": self.num_predict,
            },
        }
        try:
            with self._client() as client:
                response = client.post("/api/chat", json=payload)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise LLMError(f"Ollama chat failed for model {self.model}: {exc}") from exc
        content = response.json().get("message", {}).get("content", "").strip()
        if not content:
            raise LLMError("Ollama returned an empty response")
        return content


    def embed(self, text_input: str) -> list[float]:
        try:
            with self._client() as client:
                r=client.post("/api/embed",json={"model":self.model,"input":text_input,"keep_alive":self.keep_alive}); r.raise_for_status()
        except httpx.HTTPError as exc:
            raise LLMError(f"Ollama embed failed for model {self.model}: {exc}") from exc
        v=(r.json().get("embeddings") or [[]])[0]
        if len(v)!=768: raise LLMError(f"Expected 768-dim embedding, got {len(v)}")
        return v
    def chat_json(self, system: str, user: str, schema: dict) -> dict:
        """Structured output: forces JSON matching schema (stops rambling)."""
        raw = self.chat(system, user, temperature=0.0, json_schema=schema)
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise LLMError(f"LLM did not return valid JSON: {raw[:200]}") from exc
