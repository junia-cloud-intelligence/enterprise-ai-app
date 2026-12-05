import pytest
from backend.services import db
from pipelines.ingest import run, sales_rows
from backend.agents import sql_agent, document_agent, orchestrator
@pytest.fixture(autouse=True)
def database(tmp_path,monkeypatch):
    monkeypatch.setenv('APP_MODE','local');monkeypatch.setenv('LLM_PROVIDER','none');monkeypatch.setenv('LOCAL_DB_PATH',str(tmp_path/'test.sqlite3'));run()
def test_ingestion_is_idempotent():
    n=db.query('SELECT COUNT(*) AS n FROM sales_analytics')[0]['n'];run();assert n>0 and db.query('SELECT COUNT(*) AS n FROM sales_analytics')[0]['n']==n
def test_sql(): assert sql_agent.run('top products')['rows']
def test_documents(): assert any('return' in d['source'] for d in document_agent.run('return refund policy'))
def test_invalid_sales():
    with pytest.raises(ValueError): list(sales_rows(b'a,b\n1,2'))
def test_sql_validation():
    pytest.importorskip('sqlglot')
    assert 'sales_analytics' in sql_agent.validate('SELECT product FROM sales_analytics')
    for sql in ['DELETE FROM sales_analytics','SELECT * FROM sys.objects','SELECT product INTO x FROM sales_analytics']:
        with pytest.raises(ValueError): sql_agent.validate(sql)
def test_graph():
    pytest.importorskip('langgraph')
    r=orchestrator.ask('Which products generate the highest revenue and what is our return policy?');assert r['route']=='both' and r['sql_result']['rows'] and r['documents']
def test_health():
    from fastapi.testclient import TestClient
    from backend.main import app
    c=TestClient(app);assert c.get('/health').status_code==200 and c.get('/ready').status_code==200
