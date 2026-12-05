import logging
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from backend.config.settings import ROOT, setting, azure_mode
from backend.services import db, models
from backend.agents.orchestrator import ask
if setting('APPLICATIONINSIGHTS_CONNECTION_STRING'):
    from azure.monitor.opentelemetry import configure_azure_monitor
    configure_azure_monitor(connection_string=setting('APPLICATIONINSIGHTS_CONNECTION_STRING'))
app=FastAPI(title='Enterprise Intelligence Hub')
log=logging.getLogger(__name__)
class Question(BaseModel): question:str=Field(min_length=3,max_length=500)
@app.get('/health')
def health(): return {'status':'ok'}
@app.get('/ready')
def ready():
    try: db.query('SELECT 1 AS ready'); return {'status':'ready'}
    except Exception: raise HTTPException(503,'Database unavailable')
@app.get('/api/config')
def config(): return {'mode':'azure' if azure_mode() else 'local','model_provider':models.provider()}
@app.post('/api/ask')
def query(q:Question):
    try: return ask(q.question)
    except Exception:
        log.exception('Agent request failed')
        raise HTTPException(500,'Request failed. Check service configuration and logs.')
app.mount('/static',StaticFiles(directory=ROOT/'frontend'),name='static')
@app.get('/')
def index(): return FileResponse(ROOT/'frontend'/'index.html')
