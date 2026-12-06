import pytest
from fastapi.testclient import TestClient

from backend import main as main_module
from backend.services import dashboard
from pipelines.ingest import run


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("APP_MODE", "local")
    monkeypatch.setenv("LLM_PROVIDER", "none")
    monkeypatch.setenv("LOCAL_DB_PATH", str(tmp_path / "rag_test.sqlite3"))
    monkeypatch.delenv("APP_ACCESS_TOKEN", raising=False)
    monkeypatch.setenv("REQUIRE_APP_ACCESS", "false")

    dashboard._cached = None
    main_module._requests.clear()

    run()

    return TestClient(main_module.app)


def test_sql_only_question(client):
    response = client.post(
        "/api/ask",
        json={"question": "Top products by revenue"},
    )

    assert response.status_code == 200
    result = response.json()

    assert result["route"] == "sql"
    assert result["sql_result"]["rows"]


def test_warranty_policy_question(client):
    response = client.post(
        "/api/ask",
        json={"question": "What is the warranty policy?"},
    )

    assert response.status_code == 200
    result = response.json()

    assert result["route"] == "documents"
    assert result["documents"]
    assert any(
        doc["source"] == "warranty-policy.pdf"
        for doc in result["documents"]
    )


def test_combined_question_returns_offline_answer(client):
    response = client.post(
        "/api/ask",
        json={
            "question": "Top products by revenue and what is the warranty policy?"
        },
    )

    assert response.status_code == 200
    result = response.json()

    assert result["route"] == "both"
    assert result["sql_result"]["rows"]
    assert result["documents"]
    assert "Offline demonstration" in result["answer"]
