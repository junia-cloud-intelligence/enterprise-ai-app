# Enterprise Intelligence Hub — dashboard & multi-agent upgrade

The following installation and validation notes describe the original upgrade stage. The upgrade is now integrated in the application repository; no separate archive is required for a fresh clone. Follow the [main README](../README.md) for current deployment instructions.

## Original installation notes
Extract the upgrade archive into the existing application repository (overwrite matching source files only). Do not replace `.env`, the prepared AdventureWorks CSV, the Terraform repository, or Azure database schema. Existing requirements already include the dependencies. Run `python -m pip install -r requirements.txt` if needed and `python -m pytest -q` before deploying.

## Run locally against Azure
Set `APP_MODE=azure`, `SQL_SERVER`, `SQL_DATABASE`, `BLOB_ACCOUNT_URL`, and `BLOB_CONTAINER=raw` using the existing values. Configure `LLM_PROVIDER=openai`, `OPENAI_MODEL=gpt-4o-mini`, `OPENAI_EMBEDDING_MODEL=text-embedding-3-small` and your OpenAI key in `.env` (ignored by Git). Upload the AdventureWorks CSV if it is not already in Blob Storage and execute `python -m pipelines.ingest`. Then `python -m uvicorn backend.main:app --reload` and browse `http://127.0.0.1:8000`.

## Capabilities
- Command Center: live SQL KPI cards, monthly revenue, category share, territory ranking, top products; 90-second on-demand dashboard cache; zero LLM calls for dashboard loading.
- AI Copilot: structured OpenAI routing with a rolling six-message conversation context, SQL-only/document-only/hybrid/general/clarification branches, separate subquestions, guarded SQL with a single validation repair, deterministic chart selection, bounded evidence synthesis and page citations. Charts, data table, CSV export and SQL inspection are based on returned rows. The trace shows operational steps, not hidden model reasoning.
- Knowledge Base: actual indexed file names, page counts, chunk counts. Semantic Warehouse: schema and metric definitions. Chart.js 4.4.8 and Google Fonts require browser internet access; tables and system fonts remain usable if those services are unavailable.

## Metric scope
Azure data is a 500-sales-line historical AdventureWorks sample, not the complete business; local demo uses synthetic sales data. `order_id` is the line key. Gross revenue = quantity × unit price before discounts/tax/freight, in source currency; no currency conversion. No order-header, customer, cost, profit, inventory or actual returns metrics are supported. Policy PDFs are illustrative and not AdventureWorks operating policies.

## OpenAI and cost controls
OpenAI is billed separately. A typical SQL request uses router, planner and synthesis calls, with one optional planner retry. Document-only uses router, an embedding request and synthesis. Hybrid combines these. Prompts are in `backend/agents/prompts.py`; JSON-mode outputs are bounded. Real document cosine-distance threshold defaults to 0.78, configurable via `DOC_MAX_DISTANCE`; tune using labeled policy queries. No LLM is used for charts or dashboard queries.

## Original deployment preparation
Set `REQUIRE_APP_ACCESS=true` and provide a strong `APP_ACCESS_TOKEN` using a secure Container Apps secret, not source or Terraform state. This is a shared demonstration access code, not individual production authentication. It is held in browser memory only. API chat is capped at 12 requests/minute per application process (not distributed). Use HTTPS, one replica for the demo, read-only managed-identity SQL grants for the app, separate ETL writer identity, Key Vault for OpenAI credentials, API usage monitoring, and rotate the access code after assessment. Do not rely on prompt instructions or SQL parsing as the sole security boundary. Do not use database-touching `/ready` as a frequent health probe if conserving serverless SQL usage; `/health` is database-independent. No cloud resources are changed by this patch.

## Original upgrade validation
Python and JavaScript syntax checked. 10 tests passed in the build environment; 4 were skipped because LangGraph and SQLGlot are unavailable there. Browser smoke test used real local dashboard/document API fixtures and a mocked hybrid response, with external libraries disabled; table fallback, navigation, chat result rendering, reset and mobile layout passed. Full LangGraph and SQLGlot tests, live OpenAI/Azure SQL, semantic routing quality and Chart.js CDN rendering must be verified on the user's machine before release.


## Final application and deployment evidence — 6 December 2026

The integrated application passed 52 local automated tests. The Azure Container App serves FastAPI and the web interface; a separate Container Apps Job ingests source files. App Service was prepared but is not deployed because quota was unavailable. The deployed backend uses Key Vault secrets and managed identities. Live SQL RAG, Document RAG and Hybrid RAG were demonstrated; the cloud ETL execution succeeded and an unauthenticated protected request returned HTTP 401. See [QA evidence](qa-evidence.md) for the distinction between historical local QA and subsequent cloud checks.

### Application architecture

![Simple overview](figures/simple-architecture.png)

![Logical retrieval and ingestion flow](figures/langgraph-detailed-architecture.png)

The Blob container stores original source documents. The document retrieval path uses indexed chunks and vectors in Azure SQL. See [application architecture](application-architecture.md) for the FastAPI and LangGraph workflow.

### Command Center

![Live dashboard](figures/command-center-dashboard.png)

### SQL RAG

![Top five products by gross revenue](figures/sql-rag-response.png)

### Document RAG

![Return policy answer and retrieved evidence](figures/document-rag-response.png)
