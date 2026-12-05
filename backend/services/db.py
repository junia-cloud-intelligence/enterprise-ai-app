import sqlite3, struct, os
from contextlib import contextmanager
from backend.config.settings import ROOT, setting, azure_mode, credential

def local_path():
    return setting('LOCAL_DB_PATH', str(ROOT / 'data' / 'local.sqlite3'))

@contextmanager
def connect(write=False):
    if azure_mode():
        import pyodbc
        token = credential().get_token('https://database.windows.net/.default').token.encode('utf-16-le')
        packed = struct.pack('<I', len(token)) + token
        conn = pyodbc.connect(f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=tcp:{setting('SQL_SERVER')},1433;DATABASE={setting('SQL_DATABASE')};Encrypt=yes;TrustServerCertificate=no;LongAsMax=Yes;Connection Timeout=30;", attrs_before={1256:packed})
        conn.timeout = 20
    else:
        if write:
            conn = sqlite3.connect(local_path())
        else:
            from pathlib import Path
            conn = sqlite3.connect(Path(local_path()).resolve().as_uri()+'?mode=ro', uri=True)
    try:
        yield conn
        if write: conn.commit()
    finally:
        conn.close()

def query(sql, params=(), limit=100):
    with connect() as conn:
        cursor = conn.cursor().execute(sql, params)
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchmany(limit)]
