# Enterprise Intelligence Hub

JUNIA cloud computing final project. Live demo: [https://ca-ai-299637307.kindcliff-0cf35d3f.francecentral.azurecontainerapps.io](https://ca-ai-299637307.kindcliff-0cf35d3f.francecentral.azurecontainerapps.io) (private access code supplied separately). FastAPI, LangGraph SQL/Document/Hybrid RAG, Chart.js dashboard, Azure SQL native vectors, Blob ETL, OpenAI and Docker. Historical AdventureWorks sample (500 sales lines) plus three synthetic policy PDFs are used in the deployed demo; local bundled fixtures are synthetic.

## Local development (Windows CMD)

```cmd
conda activate enterprise-ai
python -m pip install -r requirements-dev.txt
copy .env.example .env
python -m pipelines.ingest
python -m pytest -q
python -m uvicorn backend.main:app --reload
```

Use http://127.0.0.1:8000. Only copy .env.example when creating a new .env; never overwrite existing credentials unintentionally. Offline mode uses deterministic SQL and hashed vectors. Configure a model provider in private environment settings for learned retrieval/generation. Reinitialize local data when changing embedding models. Never commit .env or credentials.

## Azure deployment

Infrastructure and complete deployment order: [https://github.com/junia-cloud-intelligence/enterprise-ai-infrastructure](https://github.com/junia-cloud-intelligence/enterprise-ai-infrastructure). The application and worker are independent Linux containers; the default UI is served by FastAPI (port 8000). App Service is an optional separate Node.js frontend, not currently deployed due to Azure F1 quota restrictions.

After ACR is provisioned and AcrPush granted, build from the reviewed application source. Existing deployed images are tagged `581f5e8`. For a new build choose its actual commit tag, set `TF_VAR_release_image_tag` to match, and use the correct registry:

```cmd
for /f %i in ('git rev-parse --short HEAD') do set "IMAGE_TAG=%i"
az acr login -n juniaaiacr299637307
docker build --platform linux/amd64 -t juniaaiacr299637307.azurecr.io/enterprise-ai-backend:%IMAGE_TAG% -f Dockerfile .
docker build --platform linux/amd64 -t juniaaiacr299637307.azurecr.io/enterprise-ai-worker:%IMAGE_TAG% -f Dockerfile.worker .
docker push juniaaiacr299637307.azurecr.io/enterprise-ai-backend:%IMAGE_TAG%
docker push juniaaiacr299637307.azurecr.io/enterprise-ai-worker:%IMAGE_TAG%
```

Use a new commit tag rather than overwriting the deployed tag. Configure the local private .env or environment for Azure SQL using the server hostname and database `enterprise_ai`, with APP_MODE=azure. Sign into Azure CLI as the Entra SQL administrator. Install ODBC Driver 18 locally. Run the schema first, then `database/workload-grants.sql` once workload identities exist (adjust identity names only for a new suffix):

```cmd
set "APP_MODE=azure"
python -m deployment.initialize_sql
python -c "from backend.services.db import connect; from pathlib import Path; sql=Path('database/workload-grants.sql').read_text(encoding='utf-8'); exec('with connect(write=True) as conn:\n    conn.cursor().execute(sql)')"
```

For the current environment the schema and grants are already configured; do not rerun initialization blindly. SQL may require a retry after serverless auto-pause. For fresh seed data run `python -m pipelines.prepare_adventureworks --help` and use the documented arguments in that script to generate the 500-row sample; upload the generated CSV and the three policy PDFs from `data/samples` to raw Blob as the authorized operator. Do not upload the bundled synthetic sales.csv alongside the AdventureWorks CSV. Use `az storage blob upload --account-name <account> --container-name raw --name <filename> --file <local-path> --auth-mode login` for each input. A new environment must be authorized through the storage firewall and SQL rules.

The cloud worker reads Blob, upserts changed sales and document chunks, and records digests; it skips unchanged files. Keep SEED_SAMPLE_DATA=false and never run overlapping jobs. Both workloads use managed identities and vault retrieval (openai-api-key); backend also requires demo-access-code. No secret values belong in Git, Terraform or Docker. Runtime variables and RBAC are defined in infrastructure. Azure mode fails closed when access is not configured. The optional frontend ZIP can be created with `python deployment\package_frontend.py "%TEMP%\enterprise-ai-frontend.zip"` if App Service becomes available.

## Validation and release

52 tests passed on merged application main. CI builds/tests both images; CD is not implemented. Live dashboard, SQL RAG, document RAG, hybrid RAG and ETL succeeded; unauthorized overview returned 401. Monitoring infrastructure deployed; verify actual telemetry separately. `/health` is liveness; `/ready` checks SQL; `/api/config` gives nonsecret configuration. Avoid sharing the demo token publicly. See [delivery report](https://github.com/junia-cloud-intelligence/enterprise-ai-infrastructure/blob/main/docs/delivery-report.md) for deployment evidence and limitations.
