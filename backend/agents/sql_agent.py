import re
from backend.services import db, models
from backend.config.settings import azure_mode

def offline_sql(question):
    q=question.lower()
    if 'region' in q: field='region'
    elif 'categor' in q: field='category'
    elif 'product' in q or 'best' in q or 'top' in q: field='product'
    else: field=None
    if field:
        top='TOP (10) ' if azure_mode() else ''
        end='' if azure_mode() else ' LIMIT 10'
        return f'SELECT {top}{field}, SUM(revenue) AS revenue FROM sales_analytics GROUP BY {field} ORDER BY revenue DESC{end}'
    return 'SELECT SUM(revenue) AS total_revenue, SUM(quantity) AS units_sold, COUNT(*) AS orders FROM sales_analytics'

def validate(sql):
    import sqlglot
    from sqlglot import exp
    dialect='tsql' if azure_mode() else 'sqlite'
    if ';' in sql.rstrip().rstrip(';') or '--' in sql or '/*' in sql: raise ValueError('Single SELECT required')
    try: trees=sqlglot.parse(sql,read=dialect)
    except sqlglot.errors.ParseError as exc: raise ValueError('Invalid SQL') from exc
    if len(trees)!=1 or not isinstance(trees[0],exp.Select): raise ValueError('Only SELECT is allowed')
    tree=trees[0]
    tables=list(tree.find_all(exp.Table))
    if not tables or any(t.name.lower()!='sales_analytics' or t.db.lower() not in ('','dbo') or t.catalog for t in tables): raise ValueError('Only sales_analytics is allowed')
    if any(n.key in {'into','command','insert','delete','update','drop','create','alter','merge','execute','transaction'} for n in tree.walk()): raise ValueError('Unsafe SQL')
    if tree.find(exp.Star) and not any(isinstance(n,exp.Count) for n in tree.walk()): raise ValueError('Explicit columns required')
    existing=tree.args.get('limit')
    if existing is not None:
        value=existing.expression
        if isinstance(value,exp.Literal) and value.is_int and 1 <= int(value.this) <= 100:
            return tree.sql(dialect=dialect)
    return tree.limit(100).sql(dialect=dialect)

def run(question):
    if models.provider()=='none': sql=offline_sql(question)
    else:
        dialect='SQL Server T-SQL' if azure_mode() else 'SQLite'
        sql=models.chat(f'Generate one read-only {dialect} SELECT query, no markdown. Only use sales_analytics(order_id,order_date,product,category,quantity,unit_price,region,revenue). Never use other tables or write data. Return at most 100 rows.',question).strip()
        sql=validate(sql)
    return {'sql':sql,'rows':db.query(sql),'source':'sales_analytics'}
