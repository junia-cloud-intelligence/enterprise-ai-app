"""Access-control regression tests: no database, Azure or paid model calls."""
from collections import deque

import pytest
from fastapi.testclient import TestClient
from backend import main


ENDPOINTS = [
    ("GET", "/api/overview", {}),
    ("GET", "/api/documents", {}),
    ("POST", "/api/ask", {"json": {"question": "Show revenue"}}),
]


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch):
    monkeypatch.setenv("APP_MODE", "azure")
    monkeypatch.setenv("LLM_PROVIDER", "none")
    monkeypatch.setenv("APP_ACCESS_TOKEN", "")
    monkeypatch.setenv("REQUIRE_APP_ACCESS", "false")
    monkeypatch.setattr(main, "_requests", deque())


def forbid_work(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unauthorized request reached protected work")
    monkeypatch.setattr(main.dashboard, "overview", forbidden)
    monkeypatch.setattr(main.db, "query", forbidden)
    monkeypatch.setattr(main, "ask", forbidden)


@pytest.mark.parametrize("method,path,kwargs", ENDPOINTS)
@pytest.mark.parametrize("flag", [None, "false"])
def test_azure_missing_token_fails_closed(monkeypatch, method, path, kwargs, flag):
    if flag is None:
        monkeypatch.delenv("REQUIRE_APP_ACCESS", raising=False)
    else:
        monkeypatch.setenv("REQUIRE_APP_ACCESS", flag)
    forbid_work(monkeypatch)
    response = TestClient(main.app).request(method, path, **kwargs)
    assert response.status_code == 503
    assert response.json()["detail"] == "Demo access is not configured"


@pytest.mark.parametrize("method,path,kwargs", ENDPOINTS)
@pytest.mark.parametrize("provided", [None, "wrong-token"])
def test_missing_or_invalid_client_token(monkeypatch, method, path, kwargs, provided):
    monkeypatch.setenv("APP_ACCESS_TOKEN", "unit-test-token")
    forbid_work(monkeypatch)
    headers = {} if provided is None else {"X-Access-Token": provided}
    response = TestClient(main.app).request(method, path, headers=headers, **kwargs)
    assert response.status_code == 401


@pytest.mark.parametrize("method,path,kwargs", ENDPOINTS)
def test_correct_token_allows_access(monkeypatch, method, path, kwargs):
    monkeypatch.setenv("APP_ACCESS_TOKEN", "unit-test-token")
    monkeypatch.setattr(main.dashboard, "overview", lambda: {"sales": 1})
    monkeypatch.setattr(main.db, "query", lambda *a, **k: [])
    monkeypatch.setattr(main, "ask", lambda *a, **k: {"answer": "test"})
    response = TestClient(main.app).request(
        method, path, headers={"X-Access-Token": "unit-test-token"}, **kwargs
    )
    assert response.status_code == 200


def test_azure_config_indicates_access_required(monkeypatch):
    monkeypatch.setattr(main.models, "provider", lambda: "none")
    client = TestClient(main.app)
    assert client.get("/api/config").json()["access_required"] is True
    assert client.get("/health").status_code == 200


def test_whitespace_token_is_not_configuration(monkeypatch):
    monkeypatch.setenv("APP_ACCESS_TOKEN", "   ")
    forbid_work(monkeypatch)
    assert TestClient(main.app).get("/api/overview").status_code == 503


def test_local_development_remains_available(monkeypatch):
    monkeypatch.setenv("APP_MODE", "local")
    monkeypatch.setattr(main.models, "provider", lambda: "none")
    monkeypatch.setattr(main.dashboard, "overview", lambda: {"sales": 1})
    client = TestClient(main.app)
    assert client.get("/api/overview").status_code == 200
    assert client.get("/api/config").json()["access_required"] is False


def test_explicit_local_access_requirement(monkeypatch):
    monkeypatch.setenv("APP_MODE", "local")
    monkeypatch.setenv("REQUIRE_APP_ACCESS", "true")
    forbid_work(monkeypatch)
    assert TestClient(main.app).get("/api/overview").status_code == 503
