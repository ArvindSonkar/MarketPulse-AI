# Phase 02: Free and paid provider abstraction

## Objective

Create normalized provider boundaries with free defaults, approved paid opt-in and offline contract tests.

## Entry and exit gates

Phase 02 COMPLETED (4/4, offline scope); P2-T01/P2-T02/P2-T03/P2-T04 COMPLETED. Phase 03 remains NOT_STARTED and requires separate authorization. Start only in an authorized session after verifying listed dependencies. Follow [AGENTS.md](../../../AGENTS.md), update [state](../DEVELOPMENT_STATE.md) before implementation and stop after one bounded task. Exit requires every task below to be COMPLETED with actual validation evidence; entering the next phase requires authorization.

## Validation convention

Commands run from the repository root. These are **future acceptance targets**: referenced application files, scripts and tests do not exist at bootstrap. Implement the named checks as part of each task, resolve supported tool versions, and record actual commands/results in SESSION_LOG.md. Use a disposable local test database for integration tests; never production data. Tests use synthetic fixtures/mocked providers, require no paid calls and must exercise the acceptance criteria. If a command changes, update this contract and explain why. Run `python scripts/validate_workflow.py` after documentation updates as well.

## P2-T01 — Provider contracts and capability registry

- Description: Provider contracts and capability registry.
- Dependencies: P1-T06
- Implementation scope: Define market data, news, analysis and embeddings protocols; normalized envelopes include source, timestamps, capabilities and error categories.
- Expected deliverables: Provider interfaces, registry, synthetic fixtures and contract tests.
- Acceptance criteria: Each contract validates timestamps/provenance; unsupported capabilities are explicit; malformed data and rate limits map to stable errors.
- Validation commands:

```powershell
backend/.venv/Scripts/python.exe -m pytest -W error backend/tests/providers/test_contracts.py
```

- Status: COMPLETED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P2-T02 — Configuration, budget and approval gates

- Description: Configuration, budget and approval gates.
- Dependencies: P2-T01
- Implementation scope: Implement typed selectors, free/local defaults and fail-closed paid authorization/budget checks; disallow live trading modes.
- Expected deliverables: Provider factory, settings guards, secret redaction and configuration tests.
- Acceptance criteria: Absent/invalid approval, budget or credentials prevents outbound paid requests; free exhaustion never falls back to paid; invalid selectors and live mode fail safely.
- Validation commands:

```powershell
backend/.venv/Scripts/python.exe -m pytest -W error backend/tests/providers/test_configuration.py
```

- Status: COMPLETED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P2-T03 — Free market, GDELT, RSS and Ollama adapters

- Description: Free market, GDELT, RSS and Ollama adapters.
- Dependencies: P2-T02
- Implementation scope: Review source permissions/capabilities; implement permitted free adapters, timeouts, throttling and local Ollama analysis/embedding clients using offline fixtures.
- Expected deliverables: Free adapters, docs/architecture/PROVIDER_POLICY.md with dated official references and offline adapter tests.
- Acceptance criteria: Mocks verify normalization, duplicates, quota handling, retries and malformed responses; missing Ollama model has a clear error; no automatic downloads or paid fallback.
- Validation commands:

```powershell
backend/.venv/Scripts/python.exe -m pytest -W error backend/tests/providers/test_free_adapters.py
```

- Status: COMPLETED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P2-T04 — Optional OpenAI and Groww data adapters

- Description: Optional OpenAI and Groww data adapters.
- Dependencies: P2-T03
- Implementation scope: Review current official contracts and terms; implement approved paid analysis and read-only market-data capabilities with mocks and bounded cost accounting. No live paid calls or order endpoints.
- Expected deliverables: Optional adapters, capability/credential-scope notes and isolation tests.
- Acceptance criteria: Mocked success and failure paths conform to contracts; all paid requests require gates; adapters expose no order placement; denied requests produce zero transport calls.
- Validation commands:

```powershell
backend/.venv/Scripts/python.exe -m pytest -W error backend/tests/providers/test_paid_adapters.py backend/tests/providers/test_isolation.py
```

- Status: COMPLETED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

P2-T01 completion (2026-12-23): typed protocols/envelopes/provenance, explicit availability, immutable capability registry and safe error boundaries implemented without adapters or dependencies. 23 deterministic synthetic contract tests PASS; shared runner PASS (57 backend tests, one explicit live skip, lint/format/mypy; 16 stdlib tests; frontend 29 tests/lint/typecheck/build; CI/workflow/foundation validators). Acceptance uses pinned backend interpreter instead of global Python. See [contract architecture](../../architecture/PROVIDER_CONTRACTS.md). P2-T02 subsequently completed; see evidence below.

P2-T02 completion (2026-12-23): factory/settings/run approval/budget and redaction deliverables implemented. 58 synthetic configuration acceptance tests PASS; final backend 115 PASS/one explicit live skip; backend lint/format/strict mypy, frontend 29 tests/lint/typecheck/build, 16 stdlib tests and all repository/CI/static infrastructure validators PASS. Acceptance uses pinned backend Python because global Python is not the backend runtime. Accounting is process-local, exact micro-INR and conservative; no adapters or paid activation. P2-T03 subsequently completed offline; see evidence below.

P2-T03 completion: 49 deterministic adapter acceptance cases PASS; backend 164 PASS/one explicit live skip, lint/format/strict mypy, frontend 29 tests/lint/typecheck/build, 16 stdlib tests and repository/CI/static checks PASS. Implemented adapters, secure injected HTTP transport, provider policy and permanent engineering standards. Completion is offline implementation only: market/RSS permissions and all live compatibility remain unverified, integrations disabled. No paid calls/models/downloads or P2-T04. See PROVIDER_POLICY.md and FREE_ADAPTERS.md.

P2-T04 completion (2026-12-23): optional Responses analysis/Groww CASH quotes, direct/factory/HTTP gates, expiring capability approvals, exact atomic cost reservations and safe usage-estimate settlement implemented. 57 synthetic acceptance cases PASS; final backend 221 PASS/one explicit live skip, Ruff/format/strict mypy, frontend 29 tests/lint/types/build, 16 stdlib tests and repository/CI/static checks PASS. Offline lock check PASS, dependencies unchanged. All mandatory offline Phase 02 exit criteria satisfied. No live interoperability/permissions/billing or production readiness claim. See [paid design](../../architecture/PAID_ADAPTERS.md) and dated [policy](../../architecture/PROVIDER_POLICY.md). Paid integrations remain disabled; no paid expenditure or Phase 03 implementation.
