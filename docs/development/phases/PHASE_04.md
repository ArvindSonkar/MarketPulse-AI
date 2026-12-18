# Phase 04: News intelligence and stock mapping

## Objective

Turn news into auditable structured events and retrieve relevant historical precedents.

## Entry and exit gates

All tasks are NOT_STARTED. Start only in an authorized session after verifying listed dependencies. Follow [AGENTS.md](../../../AGENTS.md), update [state](../DEVELOPMENT_STATE.md) before implementation and stop after one bounded task. Exit requires every task below to be COMPLETED with actual validation evidence; entering the next phase requires authorization.

## Validation convention

Commands run from the repository root. These are **future acceptance targets**: referenced application files, scripts and tests do not exist at bootstrap. Implement the named checks as part of each task, resolve supported tool versions, and record actual commands/results in SESSION_LOG.md. Use a disposable local test database for integration tests; never production data. Tests use synthetic fixtures/mocked providers, require no paid calls and must exercise the acceptance criteria. If a command changes, update this contract and explain why. Run `python scripts/validate_workflow.py` after documentation updates as well.

## P4-T01 — Structured event extraction

- Description: Structured event extraction.
- Dependencies: P3-T04
- Implementation scope: Add versioned schemas and bounded analysis prompts for event type, entities, sentiment, uncertainty and evidence; treat source text as untrusted.
- Expected deliverables: Analysis pipeline, schema validators and adversarial/malformed fixtures.
- Acceptance criteria: Malformed model output is rejected/quarantined; citations refer to actual source evidence; prompt injection cannot execute tools or alter provider policy.
- Validation commands:

```powershell
python -m pytest backend/tests/intelligence/test_extraction.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P4-T02 — Stock and sector entity linking

- Description: Stock and sector entity linking.
- Dependencies: P4-T01
- Implementation scope: Map extracted entities/aliases to the as-of NSE/BSE master; record confidence and ambiguous/no-match outcomes.
- Expected deliverables: Entity linker, sector relationships and mapping fixtures.
- Acceptance criteria: Ambiguous aliases are not forced into a confident match; symbol changes respect dates; mapping precision/coverage can be evaluated on labeled synthetic examples.
- Validation commands:

```powershell
python -m pytest backend/tests/intelligence/test_mapping.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P4-T03 — Historical event vector retrieval

- Description: Historical event vector retrieval.
- Dependencies: P4-T02
- Implementation scope: Index licensed events using versioned embeddings and pgvector; constrain retrieval by as-of time, permissions and schema.
- Expected deliverables: Embedding/index jobs, retrieval API and integration tests.
- Acceptance criteria: Future events cannot be retrieved for a historical query; model/dimension changes cannot silently mix vectors; deleted/restricted content is excluded.
- Validation commands:

```powershell
python -m pytest backend/tests/integration/test_event_retrieval.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P4-T04 — Enrichment pipeline and quality evidence

- Description: Enrichment pipeline and quality evidence.
- Dependencies: P4-T03
- Implementation scope: Join extraction, mapping and retrieval into idempotent enrichment with visible partial/error states and a labeled evaluation fixture.
- Expected deliverables: Enrichment worker, quality report command and end-to-end offline fixture.
- Acceptance criteria: Replay creates no duplicate enrichment; failures remain traceable; report contains mapping/extraction coverage, errors and versions without claiming real-world accuracy.
- Validation commands:

```powershell
python -m pytest backend/tests/intelligence/test_enrichment.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.
