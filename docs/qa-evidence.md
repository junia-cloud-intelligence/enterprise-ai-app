# Application Telemetry and QA Evidence

## 1. Environment

- Date: 6 December 2026
- QA timestamp: 2026-12-06T01:23:59.6886244+01:00
- Python: 3.11.9
- Branch: feature/carol-telemetry-qa
- Base commit at QA run: 490b339c28ce39d63eebcc5d6359537d33ed8198
- Application mode: Local
- LLM mode: Offline (`LLM_PROVIDER=none`)
- Database: Local SQLite with synthetic sample data
- Azure credentials and production secrets: Not used

## 2. Automated test results

Command:

    python -m pytest -q

Result:

    30 passed, 1 warning

The warning is an existing PyMuPDF/fitz API deprecation warning. It did not cause a test failure.

### Test coverage

- Existing application and dashboard regression tests
- RAG routing: SQL, document retrieval and combined questions
- Telemetry span creation and exception handling
- SQL injection and unsafe SQL rejection
- Verification that malicious generated SQL does not reach the database
- Readiness endpoint failure handling
- Chat rate limiting: 12 requests accepted, 13th rejected

### Focused test results

| Test file | Result |
|---|---:|
| tests/test_telemetry.py | 3 passed |
| tests/test_rag_regression.py | 3 passed |
| tests/test_security_regression.py | 8 passed |
| tests/test_operational.py | 2 passed |
| Full test suite | 30 passed |

## 3. Telemetry implementation

Implemented:

- Centralized monitoring configuration in `backend/services/telemetry.py`
- Conditional Azure Monitor initialization using `APPLICATIONINSIGHTS_CONNECTION_STRING`
- OpenTelemetry spans for RAG routing, SQL execution, document retrieval and answer generation
- ETL run-level tracing
- Error type and status recording without recording raw exception messages

Telemetry tests use an in-memory span exporter. They verify successful span creation and error handling without requiring Azure connectivity.

## 4. Security and operational checks

Verified through automated tests:

- Only permitted read-only SQL is accepted.
- Unsafe SQL statements and unsupported tables are rejected.
- Malicious generated SQL is blocked before database execution.
- Readiness failures return HTTP 503 without exposing the synthetic internal error.
- The chat rate limiter accepts 12 requests and rejects the 13th with HTTP 429.

## 5. Git and secret hygiene

- `git diff --check`: Passed
- `.env`: Git-ignored
- `.env`: Not tracked by Git
- Virtual environment: Excluded from Git

## 6. Live validation pending at the original QA run

The following checks require the infrastructure/application owner:

- Provision and verify Log Analytics and Application Insights.
- Configure `APPLICATIONINSIGHTS_CONNECTION_STRING` securely in the deployed backend and ETL environment.
- Verify telemetry export from the deployed services.
- Validate live Azure SQL and model-provider integration.
- Verify dashboards, alerts and production monitoring.

No live Azure deployment, production database operation, or real LLM API call was performed as part of this local QA.

## 7. Original QA conclusion

Local automated QA completed successfully with 30 passing tests.

The telemetry implementation, RAG regression coverage, SQL security checks and operational safeguards are ready for code review. Live Azure telemetry validation remains an owner-side deployment task.


## 8. Subsequent integrated and cloud validation — 6 December 2026

The original 30-test result above records the local telemetry QA run. After integration of the additional access-control and Key Vault tests, the combined application suite passed **52 tests with one PyMuPDF deprecation warning**. The documented final local run took 3.98 seconds. This is a separate result, not a replacement of the original QA record.

| Verification | Observed result |
|---|---|
| Integrated local tests | 52 passed |
| Application CI #10 and #11 | Successful; #11 on `main` at `5f3db45` |
| Azure SQL dashboard | Live data displayed |
| SQL, Document and Hybrid RAG | Live responses obtained |
| Container Apps ETL Job | Execution succeeded on previously ingested inputs |
| Protected API without access code | HTTP 401 |
| Application Insights | Live requests recorded |
| Azure Monitor | Three alert rules enabled; shared dashboard configured |

See [application CI](https://github.com/junia-cloud-intelligence/enterprise-ai-app/actions) and the [infrastructure delivery report](https://github.com/junia-cloud-intelligence/enterprise-ai-infrastructure/blob/main/docs/delivery-report.md). A full clean-environment redeployment, alert notification delivery, and comprehensive production monitoring verification remain unverified. These screenshots document application behavior, not a comprehensive accuracy or security audit.

### Live dashboard

![Azure SQL dashboard](figures/command-center-dashboard.png)

### SQL RAG

![Ranked products and chart](figures/sql-rag-response.png)

### Document RAG

![Policy answer and retrieved document evidence](figures/document-rag-response.png)
