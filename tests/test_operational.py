import pytest
from fastapi.testclient import TestClient

from backend import main as main_module
from backend.services import db


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("APP_MODE", "local")
    monkeypatch.setenv("REQUIRE_APP_ACCESS", "false")
    monkeypatch.delenv("APP_ACCESS_TOKEN", raising=False)

    main_module._requests.clear()

    with TestClient(main_module.app) as test_client:
        yield test_client

    main_module._requests.clear()


def test_readiness_returns_503_without_exposing_database_error(client, monkeypatch):
    def database_failure(*args, **kwargs):
        raise RuntimeError("SYNTHETIC_INTERNAL_DATABASE_ERROR")

    monkeypatch.setattr(db, "query", database_failure)

    response = client.get("/ready")

    assert response.status_code == 503
    assert "SYNTHETIC_INTERNAL_DATABASE_ERROR" not in response.text


def test_chat_rate_limit_allows_12_requests_and_rejects_13th(
    client, monkeypatch
):
    monkeypatch.setattr(
        main_module,
        "ask",
        lambda question, history: {
            "answer": "Synthetic test response",
            "route": "general",
        },
    )

    for _ in range(12):
        response = client.post(
            "/api/ask",
            json={"question": "Hello"},
        )
        assert response.status_code == 200

    response = client.post(
        "/api/ask",
        json={"question": "One more request"},
    )

    assert response.status_code == 429
    assert "Too many chat requests" in response.text
