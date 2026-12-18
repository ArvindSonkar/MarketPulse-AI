# Phase 03: Database and data collection

## Objective

Persist licensed, versioned market/news data with idempotent collection and point-in-time provenance.

## Entry and exit gates

All tasks are NOT_STARTED. Start only in an authorized session after verifying listed dependencies. Follow [AGENTS.md](../../../AGENTS.md), update [state](../DEVELOPMENT_STATE.md) before implementation and stop after one bounded task. Exit requires every task below to be COMPLETED with actual validation evidence; entering the next phase requires authorization.

## Validation convention

Commands run from the repository root. These are **future acceptance targets**: referenced application files, scripts and tests do not exist at bootstrap. Implement the named checks as part of each task, resolve supported tool versions, and record actual commands/results in SESSION_LOG.md. Use a disposable local test database for integration tests; never production data. Tests use synthetic fixtures/mocked providers, require no paid calls and must exercise the acceptance criteria. If a command changes, update this contract and explain why. Run `python scripts/validate_workflow.py` after documentation updates as well.

## P3-T01 — Schema and migration baseline

- Description: Schema and migration baseline.
- Dependencies: P2-T04
- Implementation scope: Design durable identities, market bars, news, ingestion runs, event embeddings and audit metadata; add migrations, constraints and repository interfaces.
- Expected deliverables: Database models, migration chain and migration/repository integration tests.
- Acceptance criteria: Migrations apply to an empty local test database and reapply safely; uniqueness/time constraints reject bad records; pgvector dimensions and versions are explicit.
- Validation commands:

```powershell
python -m pytest backend/tests/integration/test_migrations.py backend/tests/integration/test_repositories.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P3-T02 — NSE/BSE security master and Nifty 500 universe

- Description: NSE/BSE security master and Nifty 500 universe.
- Dependencies: P3-T01
- Implementation scope: Import permitted versioned security identifiers, aliases, exchange calendars and historical universe membership; record source/validity and gaps.
- Expected deliverables: Universe importer, synthetic NSE/BSE fixtures and provenance documentation.
- Acceptance criteria: Cross-exchange identity and symbol changes are preserved; as-of membership excludes future additions; delistings and unavailable history are explicit.
- Validation commands:

```powershell
python -m pytest backend/tests/data/test_universe.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P3-T03 — Historical market data ingestion

- Description: Historical market data ingestion.
- Dependencies: P3-T02
- Implementation scope: Collect permitted daily market history with corporate actions, session timezone rules, checkpoints, backoff and revisions.
- Expected deliverables: Market ingestion jobs, coverage reports and market ingestion tests.
- Acceptance criteria: Replaying a batch produces no duplicates; interruption resumes at recorded cursor; splits/holidays/revised bars and missing securities are handled without future leakage.
- Validation commands:

```powershell
python -m pytest backend/tests/data/test_market_ingestion.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P3-T04 — News collection and retention

- Description: News collection and retention.
- Dependencies: P3-T03
- Implementation scope: Collect GDELT/permitted RSS metadata and licensed content; deduplicate using source IDs/hashes and retain publication/ingestion times.
- Expected deliverables: News ingestion jobs, retention policy implementation and synthetic feed tests.
- Acceptance criteria: Duplicate and revised feeds preserve provenance; bounded retries handle failures; disallowed full text is not stored; retention deletion is testable.
- Validation commands:

```powershell
python -m pytest backend/tests/data/test_news_ingestion.py backend/tests/data/test_retention.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.
