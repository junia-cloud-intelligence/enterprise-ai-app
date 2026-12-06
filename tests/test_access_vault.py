from backend import main
from backend.config import access_secret
from fastapi.testclient import TestClient


def test_vault_failure_is_closed(monkeypatch):
    monkeypatch.setenv('APP_MODE', 'azure')
    monkeypatch.setenv('APP_ACCESS_SECRET_NAME', 'demo-access-code')
    monkeypatch.setenv('APP_ACCESS_TOKEN', 'must-not-fallback')
    def fail():
        raise RuntimeError('vault unavailable')
    monkeypatch.setattr(main, 'access_token', fail)
    assert TestClient(main.app).get('/api/overview', headers={'x-access-token':'must-not-fallback'}).status_code == 503


def test_missing_vault_url_does_not_fallback(monkeypatch):
    import pytest
    monkeypatch.setenv('APP_ACCESS_SECRET_NAME', 'demo-access-code')
    monkeypatch.setenv('APP_ACCESS_TOKEN', 'must-not-fallback')
    monkeypatch.setenv('KEY_VAULT_URL', '')
    with pytest.raises(RuntimeError):
        access_secret.access_token()


def test_vault_code_accepted(monkeypatch):
    monkeypatch.setenv('APP_MODE', 'azure')
    monkeypatch.setenv('APP_ACCESS_SECRET_NAME', 'demo-access-code')
    monkeypatch.setenv('APP_ACCESS_TOKEN', '')
    monkeypatch.setattr(main, 'access_token', lambda: 'demo-test')
    monkeypatch.setattr(main.dashboard, 'overview', lambda: {'ok':True})
    client=TestClient(main.app)
    assert client.get('/api/overview').status_code==401
    assert client.get('/api/overview', headers={'x-access-token':'demo-test'}).status_code==200
