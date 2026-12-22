# Task tracker

The table is the status index; phase documents contain detailed task contracts. Keep both synchronized at every checkpoint. Supported statuses: NOT_STARTED, IN_PROGRESS, COMPLETED, BLOCKED, FAILED_VALIDATION. Listed dependencies must be verified before selecting work. Commands in planned tasks do not imply implementation exists.

## Bootstrap task

## P0-T01 â€” Initialize persistent development workflow

- Description: Establish a repository-contained, resumable documentation workflow.
- Dependencies: None
- Implementation scope: Inspect the repository/tools; create permanent instructions, master plan, roadmap, all phase contracts, state, tracker, handover, session log, known issues, changelog, security placeholders and an offline documentation validator. Do not start Phase 01.
- Expected deliverables: All files required by the bootstrap request, plus scripts/validate_workflow.py.
- Acceptance criteria: All 12 phases contain independently verifiable tasks with unique IDs and required fields; dependencies and statuses agree; state/handover identify the next exact task; local links resolve; security defaults and representative Git exclusions pass; no application/dependency/model installation, credentials or paid access introduced.
- Validation commands:

```powershell
python scripts/validate_workflow.py
git -c safe.directory=C:/Users/arso0922/Desktop/MarketPulse/MarketPulse-AI diff --check
git -c safe.directory=C:/Users/arso0922/Desktop/MarketPulse/MarketPulse-AI status --short --branch
```

- Status: COMPLETED
- Known blockers: None for bootstrap. See KNOWN_ISSUES.md for future toolchain limitations.

## Status index

| Task ID | Description | Dependencies | Status | Definition |
| --- | --- | --- | --- | --- |
| P0-T01 | Initialize persistent development workflow | None | COMPLETED | [Bootstrap](#bootstrap-task) |
| P1-T01 | Repository scaffold and toolchain decisions | P0-T01 | COMPLETED | [Phase 01](phases/PHASE_01.md) |
| P1-T02 | FastAPI service skeleton | P1-T01 | COMPLETED | [Phase 01](phases/PHASE_01.md) |
| P1-T03 | Next.js dashboard skeleton | P1-T01 | COMPLETED | [Phase 01](phases/PHASE_01.md) |
| P1-T04 | Local infrastructure stack | P1-T02 | COMPLETED | [Phase 01](phases/PHASE_01.md) |
| P1-T05 | Offline CI and quality checks | P1-T02, P1-T03 | NOT_STARTED | [Phase 01](phases/PHASE_01.md) |
| P1-T06 | Foundation integration and developer runbook | P1-T04, P1-T05 | NOT_STARTED | [Phase 01](phases/PHASE_01.md) |
| P2-T01 | Provider contracts and capability registry | P1-T06 | NOT_STARTED | [Phase 02](phases/PHASE_02.md) |
| P2-T02 | Configuration, budget and approval gates | P2-T01 | NOT_STARTED | [Phase 02](phases/PHASE_02.md) |
| P2-T03 | Free market, GDELT, RSS and Ollama adapters | P2-T02 | NOT_STARTED | [Phase 02](phases/PHASE_02.md) |
| P2-T04 | Optional OpenAI and Groww data adapters | P2-T03 | NOT_STARTED | [Phase 02](phases/PHASE_02.md) |
| P3-T01 | Schema and migration baseline | P2-T04 | NOT_STARTED | [Phase 03](phases/PHASE_03.md) |
| P3-T02 | NSE/BSE security master and Nifty 500 universe | P3-T01 | NOT_STARTED | [Phase 03](phases/PHASE_03.md) |
| P3-T03 | Historical market data ingestion | P3-T02 | NOT_STARTED | [Phase 03](phases/PHASE_03.md) |
| P3-T04 | News collection and retention | P3-T03 | NOT_STARTED | [Phase 03](phases/PHASE_03.md) |
| P4-T01 | Structured event extraction | P3-T04 | NOT_STARTED | [Phase 04](phases/PHASE_04.md) |
| P4-T02 | Stock and sector entity linking | P4-T01 | NOT_STARTED | [Phase 04](phases/PHASE_04.md) |
| P4-T03 | Historical event vector retrieval | P4-T02 | NOT_STARTED | [Phase 04](phases/PHASE_04.md) |
| P4-T04 | Enrichment pipeline and quality evidence | P4-T03 | NOT_STARTED | [Phase 04](phases/PHASE_04.md) |
| P5-T01 | Prediction targets and point-in-time features | P4-T04 | NOT_STARTED | [Phase 05](phases/PHASE_05.md) |
| P5-T02 | Baseline, training splits and model candidates | P5-T01 | NOT_STARTED | [Phase 05](phases/PHASE_05.md) |
| P5-T03 | Calibration and probability contract | P5-T02 | NOT_STARTED | [Phase 05](phases/PHASE_05.md) |
| P5-T04 | Prediction persistence and read API | P5-T03 | NOT_STARTED | [Phase 05](phases/PHASE_05.md) |
| P6-T01 | Outcome maturity and label rules | P5-T04 | NOT_STARTED | [Phase 06](phases/PHASE_06.md) |
| P6-T02 | Idempotent evaluation worker | P6-T01 | NOT_STARTED | [Phase 06](phases/PHASE_06.md) |
| P6-T03 | Metrics and performance reporting | P6-T02 | NOT_STARTED | [Phase 06](phases/PHASE_06.md) |
| P6-T04 | Label quality and evaluation replay | P6-T03 | NOT_STARTED | [Phase 06](phases/PHASE_06.md) |
| P7-T01 | Versioned training datasets and MLflow lineage | P6-T04 | NOT_STARTED | [Phase 07](phases/PHASE_07.md) |
| P7-T02 | Retraining triggers and drift checks | P7-T01 | NOT_STARTED | [Phase 07](phases/PHASE_07.md) |
| P7-T03 | Champion-challenger validation gates | P7-T02 | NOT_STARTED | [Phase 07](phases/PHASE_07.md) |
| P7-T04 | Model registry, controlled promotion and rollback | P7-T03 | NOT_STARTED | [Phase 07](phases/PHASE_07.md) |
| P8-T01 | Point-in-time backtest engine | P7-T04 | NOT_STARTED | [Phase 08](phases/PHASE_08.md) |
| P8-T02 | Execution costs and risk metrics | P8-T01 | NOT_STARTED | [Phase 08](phases/PHASE_08.md) |
| P8-T03 | Paper portfolio and order simulation | P8-T02 | NOT_STARTED | [Phase 08](phases/PHASE_08.md) |
| P8-T04 | Research API and reproducibility reports | P8-T03 | NOT_STARTED | [Phase 08](phases/PHASE_08.md) |
| P9-T01 | Dashboard API integration and state handling | P8-T04 | NOT_STARTED | [Phase 09](phases/PHASE_09.md) |
| P9-T02 | News, stock and forecast views | P9-T01 | NOT_STARTED | [Phase 09](phases/PHASE_09.md) |
| P9-T03 | Evaluation, model and research views | P9-T02 | NOT_STARTED | [Phase 09](phases/PHASE_09.md) |
| P9-T04 | Dashboard accessibility and end-to-end checks | P9-T03 | NOT_STARTED | [Phase 09](phases/PHASE_09.md) |
| P10-T01 | Controlled experiment specification | P9-T04 | NOT_STARTED | [Phase 10](phases/PHASE_10.md) |
| P10-T02 | Isolated comparison runner and spend limits | P10-T01 | NOT_STARTED | [Phase 10](phases/PHASE_10.md) |
| P10-T03 | Quality, latency, coverage and cost analysis | P10-T02 | NOT_STARTED | [Phase 10](phases/PHASE_10.md) |
| P10-T04 | Comparison report UI and experiment runbook | P10-T03 | NOT_STARTED | [Phase 10](phases/PHASE_10.md) |
| P11-T01 | Scheduled pipeline orchestration | P10-T04 | NOT_STARTED | [Phase 11](phases/PHASE_11.md) |
| P11-T02 | Metrics, structured logs and alert rules | P11-T01 | NOT_STARTED | [Phase 11](phases/PHASE_11.md) |
| P11-T03 | Failure recovery and replay operations | P11-T02 | NOT_STARTED | [Phase 11](phases/PHASE_11.md) |
| P11-T04 | Operational dashboard and pipeline rehearsal | P11-T03 | NOT_STARTED | [Phase 11](phases/PHASE_11.md) |
| P12-T01 | Security, access and data-governance review | P11-T04 | NOT_STARTED | [Phase 12](phases/PHASE_12.md) |
| P12-T02 | Deployment packaging and backup restoration | P12-T01 | NOT_STARTED | [Phase 12](phases/PHASE_12.md) |
| P12-T03 | Performance and release validation | P12-T02 | NOT_STARTED | [Phase 12](phases/PHASE_12.md) |
| P12-T04 | Production handover and release decision | P12-T03 | NOT_STARTED | [Phase 12](phases/PHASE_12.md) |

P0-T01 through P1-T04 are COMPLETED. Phase 01: 4/6 completed; all 46 later tasks remain NOT_STARTED. P1-T04 is validated; its commit/push is authorized. Inspect Git history and remote refs for publication evidence. Next eligible task: **P1-T05 - Offline CI and quality checks**, only in a separately authorized session.

P1-T03 evidence remains in SESSION_LOG.md and Git checkpoint fcf5602. P1-T04 completion (2026-12-22): Compose config/start/wait, PostgreSQL/pgvector and Redis authentication, MLflow tracking, container health, Windows/Rancher-WSL loopback publication and isolated restart/recreation persistence PASS. All test resources cleaned; development containers healthy and volumes preserved. Fifteen offline tests/static policy, backend 33 tests/lint/format/mypy, frontend 29 tests/lint/typecheck, repository validators/default mode and whitespace/ignore checks PASS. P1-T04 historical Docker/network/timeout failures and corrections are retained in SESSION_LOG.md. No commit/push or P1-T05 work.
