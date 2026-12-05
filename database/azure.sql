-- Run once as the Entra SQL administrator, then create the managed identity users.
IF OBJECT_ID('dbo.sales','U') IS NULL CREATE TABLE dbo.sales (order_id INT PRIMARY KEY, order_date DATE NOT NULL, product NVARCHAR(120) NOT NULL, category NVARCHAR(80) NOT NULL, quantity INT NOT NULL, unit_price DECIMAL(12,2) NOT NULL, region NVARCHAR(80) NOT NULL);
GO
CREATE OR ALTER VIEW dbo.sales_analytics AS SELECT order_id,order_date,product,category,quantity,unit_price,region,quantity*unit_price AS revenue FROM dbo.sales;
GO
IF OBJECT_ID('dbo.document_chunks','U') IS NULL CREATE TABLE dbo.document_chunks (chunk_id VARCHAR(64) PRIMARY KEY, source NVARCHAR(512) NOT NULL, page INT NOT NULL, content NVARCHAR(MAX) NOT NULL, embedding VECTOR(1536) NOT NULL);
IF OBJECT_ID('dbo.ingestion_log','U') IS NULL CREATE TABLE dbo.ingestion_log (source NVARCHAR(450) PRIMARY KEY, digest VARCHAR(64) NOT NULL, processed_at DATETIME2 NOT NULL);
GO
-- Replace placeholders with actual managed identity names; run once separately:
-- CREATE USER [APP_IDENTITY_NAME] FROM EXTERNAL PROVIDER;
-- GRANT SELECT ON dbo.sales_analytics TO [APP_IDENTITY_NAME];
-- GRANT SELECT ON dbo.document_chunks TO [APP_IDENTITY_NAME];
-- CREATE USER [WORKER_IDENTITY_NAME] FROM EXTERNAL PROVIDER;
-- GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.sales TO [WORKER_IDENTITY_NAME];
-- GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.document_chunks TO [WORKER_IDENTITY_NAME];
-- GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.ingestion_log TO [WORKER_IDENTITY_NAME];
