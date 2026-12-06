"""Resolve the demo access code at runtime, never via Terraform state."""
from threading import Lock
from time import monotonic
from backend.config.settings import credential, setting

_lock = Lock()
_cached = None


def access_token():
    global _cached
    name = setting('APP_ACCESS_SECRET_NAME')
    if not name:
        return setting('APP_ACCESS_TOKEN')
    vault = setting('KEY_VAULT_URL')
    if not vault:
        raise RuntimeError('Access secret vault is not configured')
    with _lock:
        now = monotonic()
        if _cached and _cached[:2] == (vault, name) and now < _cached[3]:
            return _cached[2]
        from azure.keyvault.secrets import SecretClient
        token = (SecretClient(vault_url=vault, credential=credential(),
                              connection_timeout=5, read_timeout=5, retry_total=1)
                 .get_secret(name).value or '').strip()
        if token:
            _cached = (vault, name, token, monotonic() + 60)
        return token
