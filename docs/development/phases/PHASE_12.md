# Phase 12: Production readiness

## Objective

Prepare a reviewed deployable system with security controls, restore evidence and documented operating limits.

## Entry and exit gates

All tasks are NOT_STARTED. Start only in an authorized session after verifying listed dependencies. Follow [AGENTS.md](../../../AGENTS.md), update [state](../DEVELOPMENT_STATE.md) before implementation and stop after one bounded task. Exit requires every task below to be COMPLETED with actual validation evidence; entering the next phase requires authorization.

## Validation convention

Commands run from the repository root. These are **future acceptance targets**: referenced application files, scripts and tests do not exist at bootstrap. Implement the named checks as part of each task, resolve supported tool versions, and record actual commands/results in SESSION_LOG.md. Use a disposable local test database for integration tests; never production data. Tests use synthetic fixtures/mocked providers, require no paid calls and must exercise the acceptance criteria. If a command changes, update this contract and explain why. Run `python scripts/validate_workflow.py` after documentation updates as well.

## P12-T01 — Security, access and data-governance review

- Description: Security, access and data-governance review.
- Dependencies: P11-T04
- Implementation scope: Threat-model external content/API access; enforce authentication/authorization, safe defaults, retention and secret handling; assess dependency and provider permissions.
- Expected deliverables: Security review, access controls, policy records and security tests.
- Acceptance criteria: Unauthorized operations fail; untrusted content is isolated; sensitive logs/data are protected; unresolved security/license blockers prevent deployment.
- Validation commands:

```powershell
python -m pytest backend/tests/security
npm --prefix frontend run test -- security
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P12-T02 — Deployment packaging and backup restoration

- Description: Deployment packaging and backup restoration.
- Dependencies: P12-T01
- Implementation scope: Package reproducible services and migrations; document isolated deployment, backup encryption/retention and restore to a disposable environment.
- Expected deliverables: Deployment manifests, backup/restore tooling and operations runbook.
- Acceptance criteria: Configuration validates; a disposable restore recovers database/model lineage; rollback of a failed release is rehearsed; no production publish occurs without authorization.
- Validation commands:

```powershell
docker compose -f infra/compose.production.yaml config --quiet
python -m pytest backend/tests/integration/test_backup_restore.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P12-T03 — Performance and release validation

- Description: Performance and release validation.
- Dependencies: P12-T02
- Implementation scope: Run representative load/resource tests and a full regression/recovery rehearsal; set measured service objectives and record resource/cost limits.
- Expected deliverables: Release validation script, performance report and release checklist.
- Acceptance criteria: Documented workload meets declared thresholds or blocks release; memory/queue limits and degraded modes are tested; all required regression evidence is recorded.
- Validation commands:

```powershell
python scripts/validate_release.py
python scripts/validate_workflow.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P12-T04 — Production handover and release decision

- Description: Production handover and release decision.
- Dependencies: P12-T03
- Implementation scope: Review evidence, residual risks, provider approvals and operating runbooks; prepare a release candidate and exact deploy/rollback procedure. Actual publishing remains separately authorized.
- Expected deliverables: Release readiness record, operator handover and scripts/validate_release_readiness.py.
- Acceptance criteria: All prior tasks are verified; blockers and owners are explicit; backup/security/cost/rollback evidence is linked; no claim of deployment without actual authorized execution.
- Validation commands:

```powershell
python scripts/validate_release_readiness.py
python scripts/validate_workflow.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.
