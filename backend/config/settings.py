import os
from pathlib import Path
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / '.env')
def setting(name, default=''):
    return os.getenv(name, default).strip()
def azure_mode():
    return setting('APP_MODE', 'local') == 'azure'
def credential():
    from azure.identity import DefaultAzureCredential
    client_id = setting('AZURE_CLIENT_ID')
    return DefaultAzureCredential(**({'managed_identity_client_id': client_id} if client_id else {}))
def secret(env_name):
    vault, name = setting('KEY_VAULT_URL'), setting('LLM_SECRET_NAME')
    if vault and name:
        from azure.keyvault.secrets import SecretClient
        return SecretClient(vault_url=vault, credential=credential()).get_secret(name).value
    return setting(env_name)
