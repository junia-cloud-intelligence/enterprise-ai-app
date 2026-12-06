import json, re
from backend.services import db, models
from backend.config.settings import azure_mode
from backend.agents.prompts import SEMANTICS, SQL_PLANNER


def offline_sql(question):
    q=question.lower()
    field= 'region' if 'region' in q or 'territor' in q else 'category' if 'categor' in q else 'product' if any(s in q for s in ('product','best','top')) else None
    if field:
        top='TOP (10) ' if azure_mode() else ''
        end='' if azure_mode() else ' LIMIT 10'
        return f'SELECT {top}{field}, SUM(revenue) AS revenue FROM sales_analytics GROUP BY {field} ORDER BY revenue DESC{end}'
    return 'SELECT SUM(revenue) AS total_revenue, SUM(quantity) AS units_sold, COUNT(*) AS sales_lines FROM sales_analytics'


def validate(sql):
    import sqlglot
    from sqlglot import exp
    dialect='tsql' if azure_mode() else 'sqlite'
    sql=sql.strip().rstrip(';').strip()
    if not sql or len(sql)>8000 or any(s in sql for s in (';','--','/*','*/')): raise ValueError('Single SELECT required')
    try: trees=sqlglot.parse(sql,read=dialect)
    except sqlglot.errors.ParseError as exc: raise ValueError('Invalid SQL') from exc
    if len(trees)!=1 or not isinstance(trees[0],exp.Select): raise ValueError('Only SELECT is allowed')
    tree=trees[0]
    tables=list(tree.find_all(exp.Table))
    if len(tables)!=1 or any(t.name.lower()!='sales_analytics' or t.db.lower() not in ('','dbo') or t.catalog or not isinstance(t.this,exp.Identifier) for t in tables): raise ValueError('Only sales_analytics is allowed')
    forbidden={'into','command','insert','delete','update','drop','create','alter','merge','execute','transaction','subquery','union','join','cte','with','offset','lock','tablehint','queryoption','parameter','sessionparameter','placeholder'}
    for n in tree.walk():
        if n.key in forbidden: raise ValueError('Unsafe or unsupported SQL')
        if isinstance(n,exp.Star) and (not isinstance(n.parent,exp.Count) or n.parent.this is not n): raise ValueError('Explicit columns required')
        if isinstance(n,exp.Anonymous) and n.name.upper() not in {'DATEPART','DATENAME','DATEADD','DATEDIFF','FORMAT','STRFTIME','YEAR','MONTH','DAY','ISNULL','IIF','LEN','ROUND','CEILING','FLOOR','ABS','LOWER','UPPER','LTRIM','RTRIM','TRIM','NULLIF','COALESCE','CONCAT'}: raise ValueError('Unsupported SQL function')
    # Reject unexpected column references (including invented schema fields); aliases allowed.
    allowed={'order_id','order_date','product','category','quantity','unit_price','region','revenue'} | {x.alias.lower() for x in tree.expressions if x.alias}
    for col in tree.find_all(exp.Column):
        if col.name.lower() not in allowed: raise ValueError('Unknown column')
    existing=tree.args.get('limit')
    if existing is not None:
        value=existing.expression
        if isinstance(value,exp.Literal) and value.is_int and 1<=int(value.this)<=100 and not existing.args.get('limit_options'): return tree.sql(dialect=dialect)
    return tree.limit(100).sql(dialect=dialect)


def chart_for(rows, plan=None):
    plan=plan or {}
    if len(rows)<2: return {'type':'table'}
    cols=list(rows[0])
    from decimal import Decimal
    numeric=[c for c in cols if all(r.get(c) is None or isinstance(r.get(c),(int,float,Decimal)) and not isinstance(r.get(c),bool) for r in rows) and any(r.get(c) is not None for r in rows)]
    x=plan.get('x'); y=plan.get('y'); kind=plan.get('chart')
    if y not in numeric: y=next((c for c in numeric if c!=x),None)
    if x not in cols or x==y: x=next((c for c in cols if c not in numeric),None) or next((c for c in cols if c!=y),None)
    if not x or not y or x==y or kind=='table': return {'type':'table'}
    if kind not in ('bar','line','doughnut','scatter'): kind='line' if any(t in x.lower() for t in ('month','date','year')) else 'bar'
    if kind=='scatter' and x not in numeric: kind='bar'
    if kind=='doughnut' and (len(rows)>12 or any(r[y] is None or r[y]<0 for r in rows) or sum(r[y] for r in rows)<=0): kind='bar'
    return {'type':kind,'x':x,'y':y,'title':str(plan.get('title') or y.replace('_',' ').title())[:100]}


def run(question):
    plan={}
    if models.provider()=='none': sql=offline_sql(question)
    else:
        dialect='SQL Server T-SQL' if azure_mode() else 'SQLite'
        sys=SQL_PLANNER+'\n'+SEMANTICS+'\nDialect: '+dialect
        for attempt in range(2):
            plan=models.chat_json(sys,json.dumps({'question':question,'retry':attempt,'feedback':'Previous SQL was rejected; use a simple allowed SELECT.' if attempt else ''}))
            sql=plan.get('sql','')
            if not isinstance(sql,str): sql=''
            if not sql.strip(): return {'sql':'','rows':[],'source':'sales_analytics','limitation':str(plan.get('limitation') or 'The available data cannot answer this question.'),'chart':{'type':'table'}}
            try: sql=validate(sql); break
            except ValueError:
                if attempt: return {'sql':'','rows':[],'source':'sales_analytics','limitation':'The generated query did not pass the read-only SQL guard. Try a simpler question.','chart':{'type':'table'}}
    rows=db.query(sql,limit=100)
    return {'sql':sql,'rows':rows,'source':'sales_analytics','chart':chart_for(rows,plan),'row_limit':100,'possibly_truncated':len(rows)==100}
