# MarketPulse AI

MarketPulse AI is a planned stock market intelligence platform for Indian NSE/BSE equities, starting with the Nifty 500 universe. It will connect global news and market history to probabilistic forecasts, evaluate outcomes, and improve models through supervised retraining and champion-challenger validation.

**Actual status:** the development workflow and repository scaffold are implemented. Frontend, backend, infrastructure and CI directories contain placeholder READMEs only. No application, database, prediction model, ingestion job, CI pipeline, backtest or paper trading implementation exists. Validation and next steps are recorded in [development state](docs/development/DEVELOPMENT_STATE.md).

The intended stack is Next.js/React/TypeScript, Python/FastAPI, PostgreSQL/pgvector, Redis/Celery, XGBoost/LightGBM/scikit-learn, MLflow, Ollama, optional OpenAI and Groww data APIs, permitted free sources, GDELT/RSS, Docker and GitHub Actions. [Foundation decisions](docs/architecture/FOUNDATION.md) select Node 24/npm 11 and CPython 3.13/uv, with Linux workers and WSL2/Linux containers for Windows service development. These runtimes are declared, not provisioned; exact patches and dependency locks are recorded at application initialization.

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

No application dependencies are needed for these checks; both run on the existing Python 3.10 interpreter as well. Use `python scripts/validate_foundation.py --scaffold-only` to verify the current P1-T01 boundary; omit that option after later tasks create application files. There is no application start command yet. Future application validation commands in phase documents are acceptance targets and must not be described as already passing.

The first eligible next task after P1-T01 validation is **P1-T02: FastAPI service skeleton**. Follow the handover before provisioning tools or creating application files.

## Configuration and security

[.env.example](.env.example) defines proposed configuration names and safe defaults; no runtime reads them yet. It contains no working credentials. [.gitignore](.gitignore) excludes environment secrets, private data, volumes, model artifacts, dependencies and build outputs. Do not add real values to the example file. Enforce its opt-in gates in provider implementation before any external calls.

The repository remote is [ArvindSonkar/MarketPulse-AI](https://github.com/ArvindSonkar/MarketPulse-AI). The initial Git checkpoint covers completed P0-T01 and P1-T01 only; inspect Git history and remote branch state for publication evidence. Application development resumes at P1-T02.
