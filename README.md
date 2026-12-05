# Enterprise Intelligence Hub

JUNIA cloud computing project: FastAPI, HTML/CSS/JS, LangGraph SQL and document retrieval, incremental Python ingestion, Azure SQL and Blob Storage, Docker, and CI. The bundled dataset is **synthetic retail demo data**, not AdventureWorks. It contains no real business information. Replace with AdventureWorks exports mapped to the same schema if desired.

## Local development (Windows CMD / Anaconda Prompt)

```cmd
conda activate enterprise-ai
python -m pip install -r requirements-dev.txt
copy .env.example .env
python -m pipelines.ingest
python -m pytest -q
python -m uvicorn backend.main:app --reload
```

Open http://127.0.0.1:8000. Offline mode uses deterministic SQL templates and hashed word vectors, not a real LLM. Set `LLM_PROVIDER=openai` or `azure` in your local `.env` and configure model credentials to enable generated SQL, learned embeddings and synthesis. Delete local database and rerun ingestion when switching models. Never commit `.env`.

## Cloud deployment contract

- App and worker use `APP_MODE=azure`, the same LLM and embedding deployments, `SQL_SERVER` (full hostname), `SQL_DATABASE`, `BLOB_ACCOUNT_URL`, and `BLOB_CONTAINER=raw`.
- Configure Azure managed identities and database users with least privilege using `database/azure.sql`; run schema as Entra administrator first. Use Azure SQL native VECTOR(1536) and exact cosine retrieval. App identity reads views and chunks; worker writes data. Worker needs Blob Data Reader (Contributor if seeding). Key Vault secrets user if a model API key is stored there. ACR pull permissions are required for both workloads. The app can read model secrets through managed identity. Separate identities are recommended.
- Set `SEED_SAMPLE_DATA=true` on first worker run if granting Blob write permission, or upload samples securely before starting the job. Set false afterward. Ingest is incremental per changed file, not deletion synchronization; sales upserts by order ID. Do not run overlapping jobs.
- `Dockerfile` serves port 8000; `Dockerfile.worker` runs ingestion and exits. Build Linux amd64 images, push to ACR. Terraform belongs in the infrastructure repository. Public ingress should be authenticated/restricted before exposing real data or a paid model; configure ACA authentication, rate limiting, and budget controls. Local demo uses no authentication and synthetic data only.
- Application Insights instrumentation activates with `APPLICATIONINSIGHTS_CONNECTION_STRING`. Azure deployment, identity, network, CD and monitoring configuration are not included in this application starter and must be implemented and validated in infrastructure.
- CI builds both images and runs tests; CD is intentionally pending Azure resource names and federated identity.

## Health endpoints
`/health` liveness, `/ready` database connectivity, `/api/config` non-secret mode, `/docs` FastAPI API docs.
