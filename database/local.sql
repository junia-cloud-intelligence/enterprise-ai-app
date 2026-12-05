CREATE TABLE IF NOT EXISTS sales (order_id INTEGER PRIMARY KEY, order_date TEXT NOT NULL, product TEXT NOT NULL, category TEXT NOT NULL, quantity INTEGER NOT NULL, unit_price REAL NOT NULL, region TEXT NOT NULL);
CREATE VIEW IF NOT EXISTS sales_analytics AS SELECT order_id,order_date,product,category,quantity,unit_price,region,quantity*unit_price AS revenue FROM sales;
CREATE TABLE IF NOT EXISTS document_chunks (chunk_id TEXT PRIMARY KEY, source TEXT NOT NULL, page INTEGER NOT NULL, content TEXT NOT NULL, embedding TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ingestion_log (source TEXT PRIMARY KEY, digest TEXT NOT NULL, processed_at TEXT NOT NULL);
