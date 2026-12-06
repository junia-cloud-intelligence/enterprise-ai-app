# Enterprise Intelligence Hub

**Cloud-native agentic AI for enterprise analytics and document intelligence**

JUNIA ISEN · Cloud Computing Final Project · Group 3 · December 2026

[Live application](https://ca-ai-299637307.kindcliff-0cf35d3f.francecentral.azurecontainerapps.io) · [Infrastructure repository](https://github.com/junia-cloud-intelligence/enterprise-ai-infrastructure) · [Technical delivery report (PDF)](https://github.com/junia-cloud-intelligence/enterprise-ai-infrastructure/blob/main/docs/Enterprise_Intelligence_Hub_Group_3_GitHub_Report.pdf) · [Application CI](https://github.com/junia-cloud-intelligence/enterprise-ai-app/actions)

The demo access code is included in the Group 3 report submitted via JUNIA Learning. It is intentionally omitted from this public repository. The first request may take longer while serverless services resume from inactivity.

## Project overview

Enterprise Intelligence Hub is an agentic AI system that allows users to communicate directly with enterprise data through natural-language questions. Rather than writing SQL queries or manually searching business documents, users can explore sales analytics, ask policy questions and combine both types of information through a single web portal.

The application integrates a multi-intent LangGraph workflow, SQL RAG, Document RAG and Hybrid RAG. Azure SQL Database provides structured sales data and native vector retrieval over indexed document content. Azure Blob Storage stores the original data files and policy PDFs. A separate cloud ETL job prepares and indexes the data. FastAPI serves the AI backend and interactive web interface.

### Simplified application architecture

![Simple architecture](docs/figures/simple-architecture.png)

This overview shows the two knowledge paths. Document RAG retrieves PDF chunks and vectors indexed in Azure SQL by the ETL job; it does not search raw Blob files directly at question time.

### Live business dashboard

![Live business dashboard](docs/figures/command-center-dashboard.png)

## Application features

| Workspace | Purpose |
|---|---|
| Command Center | Business indicators, sales trends and interactive charts from Azure SQL. |
| AI Copilot | Natural-language questions, SQL and document retrieval, result tables, charts, evidence and follow-up suggestions. |
| Knowledge Base | Catalog of indexed policy documents and document metadata. |
| Semantic Warehouse | Overview of the analytical data model used by the assistant. |

### AI architecture and intent routing

```mermaid
flowchart LR
    U[User question] --> A[AI Agent - LangGraph]
    A --> S[SQL RAG]
    A --> D[Document RAG]
    S --> Q[(Azure SQL)]
    D --> V[(Indexed PDF chunks and vectors)]
    B[Azure Blob Storage - original PDFs and CSV] --> E[ETL Job]
    E --> Q
    E --> V
    Q --> R[Answer and evidence]
    V --> R
    R --> P[Web portal - text, charts, tables]
```

The SQL and vector tables are in the same Azure SQL database. The diagram separates their logical roles; it does not represent two database services. Blob Storage is the source of original documents, while Document RAG searches the indexed content in SQL. The agent can invoke one or both retrieval paths depending on the question.

### SQL RAG

The agent translates a natural-language business question into SQL against the approved analytics schema. The generated query is validated before execution, and the Azure SQL identity is restricted to read-only access. The response uses executed rows rather than invented figures, returning a textual explanation and, where appropriate, a chart and data table. Users can inspect the SQL and export query results.

Example: *Show the top five products by gross revenue.*

![SQL RAG example](docs/figures/sql-rag-response.png)

### Document RAG

The ETL pipeline extracts text from PDFs, splits it into overlapping chunks and generates embeddings with `text-embedding-3-small`. Indexed text, source filenames, page numbers and 1,536-dimensional vectors are stored in Azure SQL. At query time the question is embedded, relevant chunks are selected by vector distance, and the language model produces an answer grounded in the retrieved content. Document references are displayed alongside the answer.

Example: *What is the return policy?*

![Document RAG example](docs/figures/document-rag-response.png)

### Hybrid RAG

For questions involving both business figures and policy information, LangGraph executes both retrieval paths and combines their evidence. This allows a single request to connect structured sales information with unstructured business documents.

Example: *What are the top five products by gross revenue, and what is the return policy for these products?* The live test returned the five ranked products and the policy's 30-day return window. Hybrid summary formatting remains an improvement area.

## Data and ingestion

The cloud demo uses a reproducible historical AdventureWorks sample generated from six source tables, plus three synthetic policy PDFs covering returns, warranties and shipping. The project does not use confidential company data. The local offline fixtures are synthetic and are separate from the deployed sample.

| Data characteristic | Verified value |
|---|---|
| Sales lines | 500 |
| Units sold | 1,078 |
| Distinct products | 170 |
| Categories | 4 |
| Sales territories | 10 |
| Gross revenue | 455,377 (rounded, source currency) |
| Historical range | 31 May 2011 – 21 June 2014 |
| Policy documents | 3 |

Gross revenue is before discounts, tax and freight. The line identifier represents `SalesOrderDetailID`, not a distinct customer order.

The independently deployed ETL Job reads raw CSV/PDF inputs from Blob Storage using managed identity. It checks required fields, valid dates, positive quantities and duplicate line identifiers. PDF text is extracted page by page and embedded. Sales rows and document chunks are persisted in SQL, while file digests and embedding configuration are recorded in the ingestion log. Unchanged inputs are skipped; changed rows/chunks are replaced. This provides repeatable incremental ingestion but is not a full synchronization mechanism for rows removed from a source CSV.

| SQL object | Responsibility |
|---|---|
| `sales` | Structured sales-line data. |
| `sales_analytics` | Approved analytical view exposed to SQL RAG. |
| `document_chunks` | Text excerpts, page metadata and vector embeddings. |
| `ingestion_log` | File digest and processing history. |

Source: [dataset preparation](pipelines/prepare_adventureworks.py), [ETL pipeline](pipelines/ingest.py), [Azure SQL schema](database/azure.sql).

## Technology stack

| Layer | Technologies |
|---|---|
| Web backend | Python 3.11, FastAPI, Uvicorn |
| AI orchestration | LangGraph, intent routing, SQL/Document/Hybrid RAG |
| Language model | OpenAI `gpt-4o-mini` and `text-embedding-3-small` (external OpenAI API) |
| Database and retrieval | Azure SQL, T-SQL, `VECTOR(1536)`, pyodbc, SQLGlot |
| Data ingestion | Python, CSV, PyMuPDF, Azure Storage SDK |
| Web interface | HTML, CSS, JavaScript, Chart.js |
| Cloud runtime | Azure Container Apps and Container Apps Job, Azure Container Registry |
| Security | Entra managed identities, Azure Key Vault, SQL grants, access-code validation |
| Observability | Azure Monitor OpenTelemetry, Application Insights, Log Analytics |
| Engineering | Docker, GitHub Actions, pytest, Terraform (separate infrastructure repository) |

## Repository structure

```text
enterprise-ai-app/
├── backend/
│   ├── agents/              # Intent routing, SQL and document agents, prompts
│   ├── config/              # Runtime settings and access-secret retrieval
│   ├── services/            # SQL, models, dashboard and telemetry
│   └── main.py              # FastAPI endpoints
├── frontend/               # Dashboard and chatbot interface
├── pipelines/              # Data preparation and ETL
├── database/               # Azure/local SQL schemas and workload grants
├── data/samples/            # Synthetic local fixtures and policy PDFs
├── deployment/             # SQL initialization and optional frontend packaging
├── tests/                  # Unit, regression, security and telemetry tests
├── docs/                   # Application upgrade and QA notes
├── .github/workflows/ci.yml  # Application CI
├── Dockerfile              # Web application image
├── Dockerfile.worker       # ETL image
└── .env.example             # Configuration template (no credentials)
```

## Local development (Windows CMD)

Use Python 3.11, Git and a virtual environment such as Conda. Docker is needed for container builds. The following commands assume the environment is newly created or already exists (skip `conda create` if it exists).

```cmd
git clone https://github.com/junia-cloud-intelligence/enterprise-ai-app.git
cd enterprise-ai-app
conda create -n enterprise-ai python=3.11 -y
conda activate enterprise-ai
python -m pip install -r requirements-dev.txt
```

For a new local configuration only, copy `.env.example` to `.env`. Never overwrite an existing credentials file. Set `APP_MODE=local` and `LLM_PROVIDER=none` for offline testing. The offline mode uses synthetic fixtures, deterministic responses and hashed vectors rather than live model calls.

```cmd
copy .env.example .env
python -m pipelines.ingest
python -m pytest -q
python -m uvicorn backend.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). If changing embedding providers, reinitialize the local data to avoid mixing incompatible vectors. For live model calls, configure the provider and API key only in private runtime configuration.

### Runtime configuration

| Setting | Purpose |
|---|---|
| `APP_MODE` | `local` or `azure`. |
| `LLM_PROVIDER` | `none` for offline tests; `openai` for the deployed model. |
| `OPENAI_MODEL`, `OPENAI_EMBEDDING_MODEL` | Model identifiers. |
| `SQL_SERVER`, `SQL_DATABASE` | Azure SQL connection details. |
| `BLOB_ACCOUNT_URL`, `BLOB_CONTAINER` | Source object storage. |
| `AZURE_CLIENT_ID` | Workload user-assigned managed identity. |
| `KEY_VAULT_URL`, `LLM_SECRET_NAME` | Runtime secret lookup. |
| `SEED_SAMPLE_DATA` | Keep `false` in the cloud deployment. |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | Telemetry destination. |

Never commit `.env`, API keys, access codes or database credentials. Azure-mode secrets are supplied through Key Vault and the application rejects protected requests when access configuration is missing.

## Cloud deployment

The Azure infrastructure, remote state and release procedure are documented in the [infrastructure README](https://github.com/junia-cloud-intelligence/enterprise-ai-infrastructure). The deployed solution uses two independently built Linux containers: a public web/API Container App and a manually triggered Container Apps Job. The optional App Service frontend was prepared but is not deployed because F1 quota was unavailable. The running Container App serves both the web interface and API.

### Build and publish Docker images

The following commands target the existing project registry. For a fresh deployment, replace the registry name with the Terraform output. Build only reviewed source and use the actual commit tag. The historical deployed tag is `581f5e8`; do not overwrite it with different image content.

```cmd
for /f %i in ('git rev-parse --short HEAD') do set "IMAGE_TAG=%i"
az acr login -n juniaaiacr299637307
docker build --platform linux/amd64 -t juniaaiacr299637307.azurecr.io/enterprise-ai-backend:%IMAGE_TAG% -f Dockerfile .
docker build --platform linux/amd64 -t juniaaiacr299637307.azurecr.io/enterprise-ai-worker:%IMAGE_TAG% -f Dockerfile.worker .
docker push juniaaiacr299637307.azurecr.io/enterprise-ai-backend:%IMAGE_TAG%
docker push juniaaiacr299637307.azurecr.io/enterprise-ai-worker:%IMAGE_TAG%
```

Set `TF_VAR_release_image_tag` to the actual published tag in the infrastructure deployment. Docker images are pulled by managed identities with scoped AcrPull permissions. Manual release is coordinated through Terraform; CI does not automatically deploy.

### Initialize a new Azure database and seed files

For a fresh deployment only, after SQL, ACR, storage, vault and workload identities exist, install ODBC Driver 18 locally, sign in with `az login` as the authorized Entra SQL administrator and configure `SQL_SERVER`/`SQL_DATABASE` privately. The operator must be permitted by the SQL firewall.

```cmd
set "APP_MODE=azure"
python -m deployment.initialize_sql
python -c "from backend.services.db import connect; from pathlib import Path; sql=Path('database/workload-grants.sql').read_text(encoding='utf-8'); exec('with connect(write=True) as conn:\n    conn.cursor().execute(sql)')"
```

Adjust the identity names in the grants script for a new suffix. The current environment already has the schema and grants; do not reinitialize it blindly. SQL may require a retry after auto-pause. Run `python -m pipelines.prepare_adventureworks --help` for dataset preparation arguments. Upload the generated AdventureWorks CSV and the three policy PDFs to `raw` using the authorized Entra identity. Do not mix the bundled synthetic `sales.csv` into the cloud sample. Example (replace placeholders):

```cmd
az storage blob upload --account-name <account> --container-name raw --name <filename> --file <local-path> --auth-mode login
```

Create `openai-api-key` and `demo-access-code` in Key Vault through authorized runtime operations. Never supply their values as Terraform variables or commit them. Follow the infrastructure README to apply compute and start the ETL Job. The optional Node.js frontend can be packaged using `python deployment\package_frontend.py "%TEMP%\enterprise-ai-frontend.zip"` if App Service quota becomes available.

## API, security and monitoring

| Endpoint | Purpose |
|---|---|
| `GET /` | Web portal. |
| `GET /health` | Basic liveness. |
| `GET /ready` | SQL readiness. |
| `GET /api/config` | Nonsecret application configuration. |
| `GET /api/overview` | Protected analytics data. |
| `GET /api/documents` | Protected document catalog. |
| `POST /api/ask` | Protected AI query. |

Azure mode requires the demo access code for protected endpoints via the `X-Access-Token` header. The SQL guard blocks unsafe statements and restricts access to approved analytics objects; the backend also uses read-only SQL grants. The ETL worker has separate scoped write permissions and no public ingress. Input and history limits and a single-process request limiter help constrain abuse. OpenTelemetry collects application requests, timing, exceptions and AI/ETL activity for Application Insights and Log Analytics. These are demo controls, not a production security audit.

## Testing and verification

GitHub Actions runs automated application tests and Docker builds on pull requests and pushes to `main`. The local suite passed **52/52 tests**. Tests cover ingestion, RAG routing and regression behavior, SQL guards, API access control, Key Vault retrieval and telemetry. The final application CI run #11 passed on `main` at commit `5f3db45` (1m 45s); final PR run #10 also passed. See [CI history](https://github.com/junia-cloud-intelligence/enterprise-ai-app/actions) and [QA evidence](docs/qa-evidence.md).

| Live verification — 6 December 2026 | Result |
|---|---|
| Azure SQL dashboard | Successful |
| SQL, Document and Hybrid RAG | Successful |
| Cloud ETL execution | Succeeded |
| Request without access code | HTTP 401 |
| Application Insights | Live requests recorded |

The cloud ETL test used previously ingested inputs; a full clean-environment redeployment has not been rehearsed. Other limitations include cold starts, single-replica rate limiting, hybrid answer presentation and incomplete production-grade availability validation. Full deployment details and cost analysis are in the [technical report](https://github.com/junia-cloud-intelligence/enterprise-ai-infrastructure/blob/main/docs/Enterprise_Intelligence_Hub_Group_3_GitHub_Report.pdf).

## Supporting documentation

- [Application architecture and agent workflows](docs/application-architecture.md)
- [Dashboard and multi-agent upgrade](docs/INTELLIGENCE-UPGRADE.md)
- [Application telemetry and QA evidence](docs/qa-evidence.md)

## Project team

Group 3 — Fahad Farrukh, Ali Alaffi, Carol Jeffri J Antony Jayaraj and Esther Opokua Gyakari.
