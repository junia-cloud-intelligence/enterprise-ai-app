import json
from backend.services import db, models
from backend.config.settings import azure_mode, setting

def run(question):
    vec=models.embed(question)
    if azure_mode():
        rows=db.query("SELECT TOP (5) source,page,content,VECTOR_DISTANCE('cosine', embedding, CAST(CAST(? AS NVARCHAR(MAX)) AS VECTOR(1536))) AS distance FROM document_chunks ORDER BY distance",(json.dumps(vec),))
    else:
        rows=db.query('SELECT source,page,content,embedding FROM document_chunks',limit=10000)
        for row in rows: row['distance']=1-models.cosine(vec,json.loads(row.pop('embedding')))
        rows=sorted(rows,key=lambda x:x['distance'])[:5]
    threshold = 0.96 if models.provider()=='none' else float(setting('DOC_MAX_DISTANCE','0.78'))
    return [r for r in rows if float(r['distance']) < threshold]
