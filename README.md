# MarketPulse AI

MarketPulse AI is a planned stock market intelligence platform for Indian NSE/BSE equities, starting with the Nifty 500 universe. It will connect global news and market history to probabilistic forecasts, evaluate outcomes, and improve models through supervised retraining and champion-challenger validation.

**Actual status:** the development workflow, repository scaffold and minimal FastAPI backend are implemented. The backend provides typed safe settings, health/readiness endpoints and offline tests. A responsive Next.js dashboard shell and server-mediated backend connectivity check are implemented; all research features remain visibly unavailable. P1-T04 local infrastructure is implemented and verified on Rancher Desktop Moby: PostgreSQL/pgvector, Redis, MLflow, loopback networking and isolated persistence checks. P1-T05 adds validated offline CI; P1-T05 hosted execution succeeded. Offline provider adapters now exist; database adapters, predictions, ingestion, models, backtests and paper trading remain planned. Validation and next steps are recorded in [development state](docs/development/DEVELOPMENT_STATE.md).

The intended stack is Next.js/React/TypeScript, Python/FastAPI, PostgreSQL/pgvector, Redis/Celery, XGBoost/LightGBM/scikit-learn, MLflow, Ollama, optional OpenAI and Groww data APIs, permitted free sources, GDELT/RSS, Docker and GitHub Actions. [Foundation decisions](docs/architecture/FOUNDATION.md) select Node 24/npm 11 and CPython 3.13/uv, with Linux workers and WSL2/Linux containers for Windows service development. The backend now pins CPython 3.13.18 and uv 0.14.0, with locked dependencies. The frontend pins Node 24.24.0/npm 11.21.3 with package-lock.json. Infrastructure images are digest-pinned and live startup/health/network/persistence acceptance passes. See [infrastructure runbook](infra/README.md).

Default operation will use free providers without additional subscriptions. Paid integrations will be opt-in and require explicit approval. The system will support research and paper trading; automated real-money trading is excluded.

## Resume development

Read [AGENTS.md](AGENTS.md) first. It defines the mandatory read order, bounded task workflow, checkpoint requirements and recovery protocol. Continue with:

- [Master plan](docs/development/MASTER_PLAN.md): complete scope, planned architecture and constraints.
- [Roadmap](ROADMAP.md) and [task tracker](docs/development/TASK_TRACKER.md): phases, dependencies and statuses.
- [Development state](docs/development/DEVELOPMENT_STATE.md) and [handover](docs/development/HANDOVER.md): exact resume point.
- [Session log](docs/development/SESSION_LOG.md), [known issues](docs/development/KNOWN_ISSUES.md) and [changelog](CHANGELOG.md): evidence and history.

Run the documentation check from the repository root using Python's standard library:

```powershell
python scripts/validate_workflow.py
python scripts/validate_foundation.py
```

No application dependencies are needed for these repository checks; both run on the existing Python 3.10 interpreter as well. Foundation default mode is required now: --scaffold-only intentionally rejects the implemented backend. The backend requires its pinned environment; see [backend setup and validation](backend/README.md).

After backend setup, start locally from repository root:

```powershell
backend/.venv/Scripts/python.exe -m uvicorn marketpulse_api.main:create_app --factory --host 127.0.0.1 --port 8000
```

GET /health reports liveness; GET /ready defaults to service-only readiness. Neither proves database/provider availability. Stop with Ctrl+C. See [frontend setup and validation](frontend/README.md) to run the dashboard with npm.cmd --prefix frontend run dev using pinned Node 24/npm 11. The browser checks backend readiness through a same-origin server route and exposes no backend configuration. The handover records Phase 01 closure; opt-in authenticated dependency readiness is documented in the local runbook. Phase 02 is complete for offline scope; Phase 03 requires separate authorization.

## Configuration and security

[.env.example](.env.example) contains safe shared configuration and no working credentials. The backend validates its documented subset from process environment or a file explicitly selected with MARKETPULSE_ENV_FILE; it rejects live trading and incomplete paid settings, and never starts providers. Other service settings remain reserved. [.gitignore](.gitignore) excludes secrets, private data, volumes, models, dependencies and build outputs. P2-T02 implements explicit run approval and process-local budget gates; optional adapters are offline-tested and unbound by default.

The repository remote is [ArvindSonkar/MarketPulse-AI](https://github.com/ArvindSonkar/MarketPulse-AI). Checkpoint c074cf9 covers P0-T01/P1-T01. P1-T02 is checkpoint 0e3b19d. The user authorized the completed P1-T03 checkpoint with message `feat: initialize Next.js dashboard skeleton [P1-T03]`; inspect Git history and remote refs for its hash and publication evidence. Future commits and pushes require authorization.

Phase 01 closure: P1-T06 COMPLETED with authenticated service readiness and real outage/recovery acceptance. Phase 01 COMPLETED (6/6). See [local runbook](docs/architecture/LOCAL_DEVELOPMENT.md). P2-T01 contracts/registry are COMPLETED; Phase 02 COMPLETED (4/4, offline scope). P2-T02 COMPLETED; P2-T03 COMPLETED offline; P2-T04 COMPLETED offline; P3-T01 requires separate authorization. P1-T05 hosted run 51048583498 independently confirmed SUCCESS.

P2-T01 adds offline typed provider contracts, provenance/time/availability envelopes, capability registry and synthetic tests. No concrete provider adapters or external calls exist.

P2-T02 adds typed selectors, an injected provider factory, explicit scoped/expiring run approvals, exact atomic budget reservations and redacted failures. Free/local defaults remain unchanged. See [configuration architecture](docs/architecture/PROVIDER_CONFIGURATION.md). No concrete adapters, external provider calls or paid activation.

P2-T03 implements offline-tested free market/GDELT/RSS/Ollama adapters and secure injected transport. All live integrations remain disabled; source permissions, installed models and live compatibility are unverified. See [provider policy](docs/architecture/PROVIDER_POLICY.md), [adapter design](docs/architecture/FREE_ADAPTERS.md) and [engineering standards](docs/development/ENGINEERING_STANDARDS.md). Earlier no-adapter statements describe prior checkpoints.

P2-T04 completes optional offline OpenAI/Groww adapters with capability-scoped direct dispatch gates, exact atomic reservations, versioned estimates and synthetic isolation tests. No paid activation or live provider requests. See [paid adapter design](docs/architecture/PAID_ADAPTERS.md). Durable shared budgets, crash recovery and billing reconciliation remain production prerequisites. Phase 03 remains NOT_STARTED.
