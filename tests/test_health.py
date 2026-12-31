import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_health_and_ready():
    client = TestClient(create_app(Settings()))
    assert client.get("/health").json()["status"] == "ok"
    ready = client.get("/ready").json()
    assert ready["status"] == "ready"
    assert ready["checks"]["config"] == "ok"
