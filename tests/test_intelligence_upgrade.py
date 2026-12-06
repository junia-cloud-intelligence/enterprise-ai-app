import pytest
from fastapi.testclient import TestClient
from backend.services import dashboard, models
from backend.agents import sql_agent, orchestrator
from backend.main import app
from pipelines.ingest import run

@pytest.fixture
def demo(monkeypatch,tmp_path):
    monkeypatch.setenv('APP_MODE','local'); monkeypatch.setenv('LLM_PROVIDER','none')
    monkeypatch.setenv('LOCAL_DB_PATH',str(tmp_path/'test.sqlite3'))
    monkeypatch.delenv('APP_ACCESS_TOKEN',raising=False); monkeypatch.delenv('REQUIRE_APP_ACCESS',raising=False)
    monkeypatch.setattr(dashboard,'_cached',None); run()
    return TestClient(app)


def test_live_dashboard(demo):
    response=demo.get('/api/overview'); assert response.status_code==200
    d=response.json(); assert d['metrics']['sales_lines']==120
    assert d['metrics']['gross_revenue']>0 and d['monthly'] and d['categories'] and d['products'] and d['regions']
    assert sum(x['revenue'] for x in d['categories'])==pytest.approx(d['metrics']['gross_revenue'])
    assert d['mode']=='local'


def test_documents_catalog(demo):
    d=demo.get('/api/documents').json(); assert len(d['documents'])==3
    assert all(x['pages']>=1 and x['chunks']>=1 for x in d['documents'])


def test_access_gate(demo,monkeypatch):
    monkeypatch.setenv('APP_ACCESS_TOKEN','test-only-secret'); monkeypatch.setenv('REQUIRE_APP_ACCESS','true')
    assert demo.get('/api/overview').status_code==401
    assert demo.post('/api/ask',json={'question':'sales'}).status_code==401
    assert demo.get('/api/overview',headers={'X-Access-Token':'test-only-secret'}).status_code==200
    assert demo.get('/health').status_code==200
    monkeypatch.delenv('APP_ACCESS_TOKEN'); assert demo.get('/api/overview').status_code==503


def test_chart_contract():
    rows=[{'product':'a','revenue':20},{'product':'b','revenue':30}]
    assert sql_agent.chart_for(rows,{'x':'product','y':'revenue','chart':'bar'})['type']=='bar'
    assert sql_agent.chart_for(rows,{'x':'wrong','y':'wrong','chart':'line'})['x']=='product'
    assert sql_agent.chart_for(rows[:1])['type']=='table'
    assert sql_agent.chart_for([{'region':'a','revenue':-1},{'region':'b','revenue':3}],{'x':'region','y':'revenue','chart':'doughnut'})['type']=='bar'


def test_router_context(monkeypatch):
    monkeypatch.setattr(models,'provider',lambda:'openai')
    def fake(system,payload,max_tokens=850):
        assert 'previous' in payload
        return {'route':'both','sql_question':'Top revenue in Canada','document_question':'Warranty policy','direct_answer':''}
    monkeypatch.setattr(models,'chat_json',fake)
    r=orchestrator.route({'question':'And the warranty there?', 'history':[{'role':'user','content':'previous Canada revenue'}]})
    assert r['route']=='both' and r['sql_question']=='Top revenue in Canada'


def test_sql_guards(monkeypatch):
    pytest.importorskip('sqlglot'); monkeypatch.setenv('APP_MODE','azure')
    assert 'sales_analytics' in sql_agent.validate('SELECT TOP (5) product, SUM(revenue) AS gross_revenue FROM dbo.sales_analytics GROUP BY product ORDER BY gross_revenue DESC')
    for query in ['SELECT * FROM dbo.sales_analytics','SELECT product INTO x FROM sales_analytics','SELECT name FROM sys.objects','SELECT missing FROM sales_analytics','SELECT product FROM sales_analytics; DELETE FROM sales_analytics','SELECT product FROM sales_analytics UNION SELECT product FROM sales_analytics']:
        with pytest.raises(ValueError): sql_agent.validate(query)


def test_hybrid_graph(demo):
    pytest.importorskip('langgraph')
    r=demo.post('/api/ask',json={'question':'Show top products by revenue and explain the warranty policy.'})
    assert r.status_code==200
    d=r.json(); assert d['route']=='both' and d['sql_result']['rows'] and d['documents'] and d['trace']
