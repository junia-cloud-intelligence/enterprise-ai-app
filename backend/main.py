import logging, secrets, time
from threading import Lock, Event, Thread
from contextlib import asynccontextmanager
from collections import deque
from typing import Literal
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from backend.config.settings import ROOT, setting, azure_mode
from backend.config.access_secret import access_token
from backend.services import db, models, dashboard
from backend.agents.orchestrator import ask
from backend.services.telemetry import configure_monitoring

configure_monitoring()
log = logging.getLogger(__name__)


def public_grading_mode():
    return str(setting('PUBLIC_GRADING_MODE', 'false')).strip().lower() == 'true'


def warm_application(stop_event: Event):
    while not stop_event.is_set():
        try:
            db.query('SELECT 1 AS ready')
            dashboard.overview()
        except Exception:
            log.exception('Application warm-up failed')
        if stop_event.wait(30):
            break


@asynccontextmanager
async def lifespan(app: FastAPI):
    stop_event = Event()
    if azure_mode() and public_grading_mode():
        Thread(target=warm_application, args=(stop_event,),
               name='application-warmup', daemon=True).start()
    try:
        yield
    finally:
        stop_event.set()


app = FastAPI(title='Enterprise Intelligence Hub', lifespan=lifespan)


class Turn(BaseModel):
    role: Literal['user', 'assistant']
    content: str = Field(max_length=1800)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=1200)
    history: list[Turn] = Field(default_factory=list, max_length=6)


def access_required():
    if public_grading_mode():
        return False
    return (azure_mode() or bool(setting('APP_ACCESS_SECRET_NAME'))
            or bool(setting('APP_ACCESS_TOKEN'))
            or setting('REQUIRE_APP_ACCESS', 'false').lower() == 'true')


def access(x_access_token: str = Header(default='')):
    if public_grading_mode():
        return
    try:
        token = access_token()
    except Exception:
        log.warning('Demo access secret unavailable')
        raise HTTPException(503, 'Demo access is not configured')
    if access_required() and not token:
        raise HTTPException(503, 'Demo access is not configured')
    if token and not secrets.compare_digest(token.encode(), x_access_token.encode()):
        raise HTTPException(401, 'Demo access code required')


_lock = Lock()
_requests = deque()


def rate_limit():
    if public_grading_mode():
        return
    # Global single-process guard: not a distributed production rate limiter.
    with _lock:
        now = time.monotonic()
        while _requests and now - _requests[0] > 60:
            _requests.popleft()
        if len(_requests) >= 12:
            raise HTTPException(429, 'Too many chat requests; try again in a minute.')
        _requests.append(now)


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.get('/ready')
def ready():
    try:
        db.query('SELECT 1 AS ready')
        return {'status': 'ready'}
    except Exception:
        raise HTTPException(503, 'Database unavailable')


@app.get('/api/config')
def config():
    return {'mode': 'azure' if azure_mode() else 'local',
            'model_provider': models.provider(), 'access_required': access_required()}


@app.get('/api/overview', dependencies=[Depends(access)])
def overview():
    try:
        return dashboard.overview()
    except Exception:
        log.exception('Dashboard failed')
        raise HTTPException(503, 'Dashboard data unavailable. Verify database and ingestion.')


@app.get('/api/documents', dependencies=[Depends(access)])
def documents():
    try:
        return {'documents': db.query('SELECT source, COUNT(*) AS chunks, COUNT(DISTINCT page) AS pages FROM document_chunks GROUP BY source ORDER BY source')}
    except Exception:
        raise HTTPException(503, 'Document catalog unavailable')


@app.post('/api/ask', dependencies=[Depends(access), Depends(rate_limit)])
def query(q: Question):
    try:
        r = ask(q.question, [t.model_dump() for t in q.history])
        return {k: v for k, v in r.items() if k in ('answer', 'route', 'sql_result', 'documents', 'suggestions', 'trace')}
    except Exception:
        log.exception('Agent request failed')
        raise HTTPException(500, 'Request failed. Check service configuration and logs.')


app.mount('/static', StaticFiles(directory=ROOT / 'frontend'), name='static')


@app.get('/')
def index():
    return FileResponse(ROOT / 'frontend' / 'index.html')
