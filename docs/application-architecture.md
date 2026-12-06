# Application Architecture Notes

## 1. Purpose

This document explains how the Enterprise Intelligence Hub application works internally. It focuses on the application repository and complements the infrastructure delivery report.

## 2. High-level flow

The platform allows a user to ask one question through a single interface. The application then decides whether the answer should come from structured business data, indexed policy documents, or both.

![Simple architecture](figures/simple-architecture.png)

The simplified figure identifies the original document store; the actual query-time retrieval uses indexed text and vectors in the same Azure SQL database as the sales data.

## 3. Detailed architecture

The application is organized around a FastAPI backend and a LangGraph-driven agent orchestration layer.

![Detailed application architecture](figures/langgraph-detailed-architecture.png)

## 4. Main components

### 4.1 Web portal

The frontend provides four user-facing experiences:

- **Command Center** for dashboard KPIs and charts
- **AI Copilot** for natural-language questions
- **Knowledge Base** for indexed document visibility
- **Semantic Warehouse** for schema and metric definitions

The portal displays answers, charts, tabular results and supporting document references.

### 4.2 FastAPI backend

FastAPI exposes the application routes and acts as the control layer between the portal and the data/AI services. It handles:

- request validation
- access-code verification
- API routing
- response formatting
- service orchestration
- telemetry hooks

### 4.3 LangGraph AI agent

LangGraph is used as the orchestration engine. Its role is not just to generate text, but to decide which retrieval path should run.

The agent classifies the user request into one of these paths:

- SQL
- Document
- Hybrid
- General guidance
- Clarification

This routing logic makes the system easier to control and easier to explain than a single opaque prompt.

### 4.4 SQL RAG

For analytical questions, the SQL agent converts the natural-language request into a query against the approved analytics layer in Azure SQL. The generated SQL is validated before execution. The result is then transformed into a readable answer and, when suitable, a chart.

Examples:

- top products by revenue
- revenue over time
- category-level performance
- territory comparisons

### 4.5 Document RAG

For policy and document questions, the application searches indexed document chunks stored in Azure SQL. These chunks were created during ingestion from the original PDFs stored in Azure Blob Storage.

Each chunk contains:

- extracted text
- source filename
- page number
- vector embedding

The answer is instructed to use the retrieved evidence and displays page references. This is not a guarantee of factual correctness.

### 4.6 Hybrid RAG

For mixed questions, the application combines both SQL and document retrieval. This is the most important “enterprise intelligence” behavior because it allows the user to connect operational business data with business policy or support documentation.

### 4.7 ETL job

The ETL job is a separate execution unit. It:

- reads source CSV and PDF files from Azure Blob Storage
- validates and cleans structured data
- extracts and chunks document text
- creates embeddings
- writes structured rows and document chunks into Azure SQL
- records ingestion history

This separation keeps ingestion independent from the interactive web application.

### 4.8 Request execution and evidence

```mermaid
flowchart TD
    U[Browser portal] --> F[FastAPI request validation and access check]
    F --> R[LangGraph intent routing]
    R -->|SQL or hybrid| S[Generate and validate read-only SQL]
    R -->|Document or hybrid| D[Embed question and retrieve PDF chunks]
    R -->|General or clarification| C[General or clarification response]
    S --> Q[(Azure SQL sales analytics)]
    D --> V[(Azure SQL document vectors)]
    Q --> A[Evidence-based answer synthesis]
    V --> A
    A --> P[Text, rows, charts and citations]
    C --> P
    P --> U
    B[Raw CSV and PDFs in Blob Storage] --> E[Independent ETL job]
    E --> Q
    E --> V
```

This is a logical view, not a literal export of the LangGraph node definitions. The backend uses scoped SQL grants, runtime Key Vault secrets and managed identities. Dashboard requests query SQL directly and do not invoke an LLM. See [orchestration source](../backend/agents/orchestrator.py), [SQL agent](../backend/agents/sql_agent.py), [document agent](../backend/agents/document_agent.py), [FastAPI entry point](../backend/main.py) and [ETL source](../pipelines/ingest.py).

## 5. Azure services used by the application

| Service | Role |
|---|---|
| Azure SQL Database | Structured analytics data and indexed document chunks |
| Azure Blob Storage | Original source CSV and PDF files |
| Azure Container Apps | Hosts the FastAPI web application |
| Azure Container Apps Job | Runs the ETL pipeline |
| Azure Key Vault | Stores secrets and sensitive configuration |
| Azure Monitor / Application Insights | Collects telemetry and traces |

## 6. Screenshots

### Command Center

![Command Center](figures/command-center-dashboard.png)

### SQL RAG answer

![SQL RAG answer](figures/sql-rag-response.png)

### Document RAG answer

![Document RAG answer](figures/document-rag-response.png)

## 7. Why this design was chosen

This design was chosen because it separates concerns clearly:

- the frontend focuses on interaction
- FastAPI focuses on orchestration and API behavior
- LangGraph focuses on routing and flow logic
- Azure SQL provides controlled analytical and semantic retrieval
- Blob Storage keeps raw input files separate from retrieval tables
- the ETL job keeps ingestion independent from live user traffic

This makes the system easier to test, easier to explain in the report, and more aligned with cloud-native design principles.

## 8. Limitations

Current limitations include:

- serverless cold starts may increase first-response latency
- the demo uses a limited sample dataset
- hybrid response formatting can still be improved
- the document corpus is small and illustrative
- the access code is a demonstration control, not full end-user authentication

## 9. Related documents

- [Main README](../README.md)
- [Upgrade notes](INTELLIGENCE-UPGRADE.md)
- [QA evidence](qa-evidence.md)
