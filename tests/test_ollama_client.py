import httpx
import pytest

from app.llm.ollama_client import LLMError, OllamaClient


def make_client(handler):
    return OllamaClient(model="qwen3:4b", transport=httpx.MockTransport(handler))


def test_health_lists_models():
    def handler(request):
        return httpx.Response(200, json={"models": [{"name": "qwen3:4b"}]})
    assert make_client(handler).health() == ["qwen3:4b"]


def test_chat_temperature_zero_and_small_context():
    seen = {}
    def handler(request):
        import json
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"message": {"content": "SELECT 1"}})
    assert make_client(handler).chat("sys", "user") == "SELECT 1"
    assert seen["options"]["temperature"] == 0.0
    assert seen["options"]["num_ctx"] == 2048
    assert seen["options"]["num_predict"] == 384
    assert seen["keep_alive"] == "30s"
    assert seen["stream"] is False


def test_health_error_is_clear():
    def handler(request):
        raise httpx.ConnectError("refused", request=request)
    with pytest.raises(LLMError, match="Ollama not reachable"):
        make_client(handler).health()
