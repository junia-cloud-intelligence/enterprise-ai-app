-- Run as the Entra SQL administrator after the managed identities exist.
-- Confirm these identity names against the deployed identities first.
IF DB_NAME() <> N'enterprise_ai'
    THROW 50001, 'Run this script in the enterprise_ai database.', 1;

IF DATABASE_PRINCIPAL_ID(N'id-enterprise-ai-backend-299637307') IS NULL
    CREATE USER [id-enterprise-ai-backend-299637307] FROM EXTERNAL PROVIDER;

IF DATABASE_PRINCIPAL_ID(N'id-enterprise-ai-worker-299637307') IS NULL
    CREATE USER [id-enterprise-ai-worker-299637307] FROM EXTERNAL PROVIDER;

-- Backend: read only the objects used by the dashboard and document search.
GRANT SELECT ON OBJECT::dbo.sales_analytics TO [id-enterprise-ai-backend-299637307];
GRANT SELECT ON OBJECT::dbo.document_chunks TO [id-enterprise-ai-backend-299637307];

-- Worker: read and replace rows in its three ingestion tables.
GRANT SELECT, INSERT, DELETE ON OBJECT::dbo.sales TO [id-enterprise-ai-worker-299637307];
GRANT SELECT, INSERT, DELETE ON OBJECT::dbo.document_chunks TO [id-enterprise-ai-worker-299637307];
GRANT SELECT, INSERT, DELETE ON OBJECT::dbo.ingestion_log TO [id-enterprise-ai-worker-299637307];

-- The frontend does not connect directly to SQL.