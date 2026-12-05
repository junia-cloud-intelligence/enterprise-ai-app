import json
from backend.services import db, models
from backend.config.settings import azure_mode

def run(question):
    vec=models.embed(question)
    if azure_mode():
        rows=db.query("SELECT TOP (3) source,page,content,VECTOR_DISTANCE('cosine', embedding, CAST(? AS VECTOR(1536))) AS distance FROM document_chunks ORDER BY distance",(json.dumps(vec),))
    else:
        rows=db.query('SELECT source,page,content,embedding FROM document_chunks',limit=10000)
        for row in rows: row['distance']=1-models.cosine(vec,json.loads(row.pop('embedding')))
        rows=sorted(rows,key=lambda x:x['distance'])[:3]
    return [r for r in rows if r['distance'] < 0.96]
