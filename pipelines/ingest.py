import csv, io, json, hashlib, logging, datetime
from pathlib import Path
from backend.config.settings import ROOT, setting, azure_mode, credential
from backend.services.db import connect
from backend.services.telemetry import configure_monitoring, stage
from backend.services.models import embed, provider
logging.basicConfig(level=logging.INFO)
log=logging.getLogger(__name__)

def source_files():
    if not azure_mode():
        for path in sorted((ROOT/'data'/'samples').iterdir()):
            if path.suffix.lower() in ('.csv','.pdf','.txt'):
                yield path.name,path.read_bytes()
        return
    from azure.storage.blob import BlobServiceClient
    container=BlobServiceClient(account_url=setting('BLOB_ACCOUNT_URL'),credential=credential()).get_container_client(setting('BLOB_CONTAINER','raw'))
    if setting('SEED_SAMPLE_DATA','false').lower()=='true':
        from azure.core.exceptions import ResourceExistsError
        for path in (ROOT/'data'/'samples').iterdir():
            if path.suffix.lower() in ('.csv','.pdf','.txt'):
                try: container.upload_blob(path.name,path.read_bytes(),overwrite=False)
                except ResourceExistsError: pass
    for blob in container.list_blobs():
        if Path(blob.name).suffix.lower() in ('.csv','.pdf','.txt'):
            yield blob.name,container.download_blob(blob.name).readall()

def pages(name, raw):
    if name.lower().endswith('.txt'): return [(1,raw.decode('utf-8'))]
    import fitz
    with fitz.open(stream=raw,filetype='pdf') as pdf:
        return [(i+1,p.get_text()) for i,p in enumerate(pdf)]

def sales_rows(raw):
    from decimal import Decimal
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    expected={'order_id','order_date','product','category','quantity','unit_price','region'}
    if not expected.issubset(reader.fieldnames or []): raise ValueError('Invalid sales columns')
    seen=set()
    for r in reader:
        oid=int(r['order_id']); qty=int(r['quantity']); price=Decimal(r['unit_price']); date=datetime.date.fromisoformat(r['order_date'])
        if oid<=0 or qty<=0 or not price.is_finite() or price<0 or oid in seen or not all(r[k].strip() for k in ['product','category','region']): raise ValueError(f'Invalid or duplicate order {oid}')
        seen.add(oid)
        yield (oid,date.isoformat(),r['product'],r['category'],qty,float(price),r['region'])

def _run():
    if not azure_mode():
        with connect(write=True) as conn: conn.executescript((ROOT/'database'/'local.sql').read_text())
    for name,raw in source_files():
        digest=hashlib.sha256(raw+(provider()+'|'+setting('OPENAI_EMBEDDING_MODEL')+'|'+setting('AZURE_OPENAI_EMBEDDING_DEPLOYMENT')).encode()).hexdigest()
        with connect(write=True) as conn:
            c=conn.cursor()
            old=c.execute('SELECT digest FROM ingestion_log WHERE source=?',(name,)).fetchone()
            if old and old[0]==digest:
                log.info('Skipped unchanged %s',name); continue
            if name.lower().endswith('.csv'):
                for row in sales_rows(raw):
                    if azure_mode():
                        c.execute('DELETE FROM sales WHERE order_id=?',(row[0],))
                        c.execute('INSERT INTO sales VALUES (?,?,?,?,?,?,?)',row)
                    else: c.execute('INSERT OR REPLACE INTO sales VALUES (?,?,?,?,?,?,?)',row)
            else:
                c.execute('DELETE FROM document_chunks WHERE source=?',(name,))
                for page,text in pages(name,raw):
                    words=text.split()
                    for i in range(0,len(words),180):
                        chunk=' '.join(words[i:i+200]); cid=hashlib.sha256(f'{name}:{page}:{i}'.encode()).hexdigest()
                        vector=json.dumps(embed(chunk))
                        expr='CAST(CAST(? AS NVARCHAR(MAX)) AS VECTOR(1536))' if azure_mode() else '?'
                        c.execute(f'INSERT INTO document_chunks (chunk_id,source,page,content,embedding) VALUES (?,?,?,?,{expr})',(cid,name,page,chunk,vector))
            now=datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat(timespec='seconds')
            c.execute('DELETE FROM ingestion_log WHERE source=?',(name,))
            c.execute('INSERT INTO ingestion_log VALUES (?,?,?)',(name,digest,now))
            log.info('Processed %s',name)
def run():
    configure_monitoring()

    with stage("etl.run"):
        _run()


if __name__ == "__main__":
    run()
