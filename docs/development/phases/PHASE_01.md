# Phase 01: Project foundation

## Objective

Establish a reproducible repository and local service skeleton without introducing domain predictions.

## Entry and exit gates

P1-T01 through P1-T06 are COMPLETED. Phase 01 is COMPLETED (6/6 tasks complete). Start only in an authorized session after verifying listed dependencies. Follow [AGENTS.md](../../../AGENTS.md), update [state](../DEVELOPMENT_STATE.md) before implementation and stop after one bounded task. Exit requires every task below to be COMPLETED with actual validation evidence; entering the next phase requires authorization.

## Validation convention

Commands run from the repository root. P1-T01 repository checks and P1-T02 backend checks now exist; P1-T03 commands now exist; P1-T04 runtime acceptance is verified; P1-T05 local CI checks now exist; P1-T06 integration acceptance is now verified. Backend commands below use the isolated Windows interpreter; Linux uses backend/.venv/bin/python or the locked uv environment. Implement later checks within their task and record actual results. Use disposable local test data for integration, never production data. Tests use synthetic fixtures/mocks and no paid calls. Document changes to acceptance commands with a reason.

## P1-T01 — Repository scaffold and toolchain decisions

- Description: Repository scaffold and toolchain decisions.
- Dependencies: P0-T01
- Implementation scope: Inspect and preserve bootstrap files; choose supported compatible runtime versions using current official documentation; create source directories and architecture records only. No application initialization in this task.
- Expected deliverables: docs/architecture/FOUNDATION.md, frontend/README.md, backend/README.md, infra/README.md, .github/workflows/README.md, runtime version declarations and scripts/validate_foundation.py.
- Acceptance criteria: Decisions name versions, Windows setup, package managers and service boundaries; all skeleton paths exist; no app or provider is initialized; scaffold validator checks these decisions and paths.
- Validation commands:

```powershell
python scripts/validate_foundation.py --scaffold-only
python scripts/validate_workflow.py
```

- Status: COMPLETED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

Completion evidence (2026-12-18): all nine deliverables exist; both commands pass, nine negative probes plus future-source compatibility pass, and Python syntax compilation passes. See [session log](../SESSION_LOG.md) and [foundation decisions](../../architecture/FOUNDATION.md). The --scaffold-only option verifies this task's historical boundary; use default mode after later application initialization. Exact runtime patches/dependency locks are deliberately recorded at initialization; the selected runtime lines and managers are declared now. No application lint/typecheck/tests are applicable yet.

## P1-T02 — FastAPI service skeleton

- Description: FastAPI service skeleton.
- Dependencies: P1-T01
- Implementation scope: Initialize a minimal Python backend with typed settings, dependency locks, health/readiness APIs and offline tests. No data ingestion or model inference.
- Expected deliverables: backend/ service source, dependency manifest/lock, startup instructions and health/settings tests.
- Acceptance criteria: Health returns expected status; readiness exposes unavailable dependencies safely; invalid config fails without revealing secrets; no paid calls occur at import/startup.
- Validation commands:

```powershell
backend/.venv/Scripts/python.exe -m pytest -W error backend/tests/test_health.py backend/tests/test_settings.py
backend/.venv/Scripts/ruff.exe check backend
backend/.venv/Scripts/ruff.exe format --check backend
backend/.venv/Scripts/python.exe -m mypy --config-file backend/pyproject.toml backend/src
python scripts/validate_workflow.py
python scripts/validate_foundation.py
```

- Status: COMPLETED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

Completion evidence (2026-12-18): source, tests and lockfile survived interruption. All listed checks pass under the isolated CPython 3.13.18 environment: 33 tests with warnings as errors, lint/format, strict source types and both repository validators. Locked offline sync/check and three real loopback startup scenarios also pass; see SESSION_LOG.md. Default readiness is service-only; required dependencies without a concrete check return 503. No database/Redis/provider adapter is implemented in this task. Linux/full-stack behavior is unverified and belongs to later work.

## P1-T03 — Next.js dashboard skeleton

- Description: Next.js dashboard skeleton.
- Dependencies: P1-T01
- Implementation scope: Initialize Next.js/React/TypeScript with an accessible shell and API client boundary; no prediction or portfolio functionality.
- Expected deliverables: frontend/ application, dependency lock, documented lint/typecheck/build scripts and basic shell.
- Acceptance criteria: Production build, lint and typecheck succeed; browser configuration contains no server secrets; placeholders explicitly indicate unavailable functionality.
- Validation commands:

```powershell
npm.cmd --prefix frontend ci --dry-run --ignore-scripts --no-audit --no-fund
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run test:e2e
python scripts/check_frontend_backend.py
python scripts/validate_workflow.py
python scripts/validate_foundation.py
```

- Status: COMPLETED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

Validation setup: use Node 24.24.0/npm 11.21.3 as documented in frontend/README.md. Commands now include contract/browser tests, real FastAPI connectivity and lock consistency checks to verify the expanded user acceptance requirements. No infrastructure or provider calls. Completion evidence (2026-12-21): lock dry run, lint, strict types, 29 unit tests, production build, seven Edge browser scenarios and real Next.js/FastAPI smoke pass; both repository validators and whitespace checks pass. Backend secrets/configuration excluded from HTML/browser assets and sanitized status output. All temporary servers stopped. Windows/Edge only; Linux, hosted CI and full accessibility audit remain future work. See SESSION_LOG.md for failure/recovery details.

## P1-T04 — Local infrastructure stack

- Description: Local infrastructure stack.
- Dependencies: P1-T02
- Implementation scope: Define Docker services for PostgreSQL/pgvector, Redis and MLflow, with loopback binding, ignored persistent volumes and health checks; provide deterministic health verification.
- Expected deliverables: infra/compose.yaml, local setup runbook and scripts/check_local_stack.py.
- Acceptance criteria: Compose config validates; started local services pass readiness checks including pgvector extension availability; secrets and volumes are excluded; restart preserves test data.
- Validation commands:

```powershell
python scripts/init_local_stack.py
python scripts/check_local_stack.py --static
python -m unittest discover -s scripts/tests -p test_local_stack.py -v
docker compose -f infra/compose.yaml config --quiet
docker compose -f infra/compose.yaml up -d
docker compose -f infra/compose.yaml up -d --wait --wait-timeout 180
python scripts/check_local_stack.py
python scripts/check_local_stack.py --persistence
python scripts/validate_workflow.py
python scripts/validate_foundation.py
```

- Status: COMPLETED
- Known blockers: None for P1-T04 acceptance. Native Ubuntu Docker integration is unavailable; the Windows CLI to Rancher WSL Engine workflow is verified. Production authentication/backups and application adapters remain later work.

Completion evidence (2026-12-22): recovered existing implementation and completed runtime acceptance using Rancher Desktop Moby (Windows CLI 29.9.3-rd, Linux Engine 29.9.2, Compose v5.7.0, default context). Compose config/up/wait, PostgreSQL 18.7 authentication and pgvector 1.0.0 SQL, Redis 8.12.2 authentication, MLflow 3.18.2 APIs, all health checks and Windows/Rancher-WSL loopback networking PASS. Isolated test verified SQL, Redis, MLflow metadata and text artifact survival after restart and container recreation; cleanup confirmed with no test resources remaining. Fifteen offline tests, static policy, script lint/format/compilation, both repository validators/default mode and Git whitespace/ignore checks PASS. Backend 33 tests/lint/format/mypy and frontend 29 tests/lint/typecheck PASS; source/locks unchanged. No commit/push or P1-T05. Failure/recovery evidence is preserved in SESSION_LOG.md.

Scoped runtime corrections: the prepared internal-only development network prevented host publication, so it now uses a project bridge with explicit/default loopback binding; disposable tests remain internal and portless. Checker verifies active bindings and host protocols, not just requested config. MLflow test HTTP deadline increased from 5 to a bounded 15 seconds following a post-restart timeout; exact persistence assertions retained and no automatic retries. Commands include setup and isolated persistence to enforce the original contract. Run using the environment owning Docker; see infra/README.md.

## P1-T05 — Offline CI and quality checks

- Description: Offline CI and quality checks.
- Dependencies: P1-T02, P1-T03
- Implementation scope: Add GitHub Actions with supported pinned tools, locked installs, backend tests, frontend lint/typecheck/build and workflow validation; no live providers or deployment.
- Expected deliverables: CI workflow, shared quality configuration and scripts/validate_ci.py.
- Acceptance criteria: CI definition includes each local check and least permissions, no deployment/secrets/paid access; equivalent local checks pass; any hosted run not executed is recorded as pending evidence.
- Validation commands:

```powershell
python scripts/validate_ci.py
python scripts/validate_workflow.py
backend/.venv/Scripts/python.exe -m pytest -W error backend/tests/test_health.py backend/tests/test_settings.py
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

- Status: COMPLETED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

Completion evidence (2026-12-22): shared quality runner PASS: CI policy, both repository validators, 16 stdlib tests (seven CI mutation probes), static infrastructure policy, 33 backend tests/lint/format/mypy, frontend lint/typecheck/29 tests/production build. Hosted Linux run 51048583498 subsequently succeeded for 2bdad61; independently verified during P1-T06. Commands use the pinned backend interpreter rather than global Python. Full local command: python scripts/run_quality.py.

## P1-T06 — Foundation integration and developer runbook

- Description: Foundation integration and developer runbook.
- Dependencies: P1-T04, P1-T05
- Implementation scope: Connect app health to local services; document startup/shutdown, migration entry point and troubleshooting; close foundation only after integration evidence.
- Expected deliverables: docs/architecture/LOCAL_DEVELOPMENT.md and backend/tests/integration/test_foundation.py.
- Acceptance criteria: A fresh local configuration starts successfully; dependency outage produces a useful readiness error; reconnect works; onboarding steps are reproducible and no provider activity occurs.
- Validation commands:

```powershell
backend/.venv/Scripts/python.exe -m pytest -W error backend/tests/integration/test_foundation.py
python scripts/validate_workflow.py
```

- Status: COMPLETED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

P1-T06 completion: fresh explicit dotenv configuration and authenticated PostgreSQL/pgvector/Redis readiness PASS. Real project postgres and redis stop/start each yield 503 then 200 in the same app; liveness stays 200, finally restores services and volumes remain intact. Live test exit 0: 2 passed (19.11 seconds). Windows test required -p no:cacheprovider and a unique checked workspace --basetemp because shared pytest directories had incompatible permissions. Enable MARKETPULSE_LIVE_TEST=1 and MARKETPULSE_OUTAGE_TEST=1 only for explicit local acceptance. Shared regression runner PASS; migration boundary documented without premature schema work. P1-T05 hosted CI success independently verified. Phase 01 closure review PASS; Phase 02 remains NOT_STARTED.
