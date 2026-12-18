# Phase 08: Backtesting and paper trading

## Objective

Evaluate research strategies with point-in-time execution assumptions and a paper-only ledger.

## Entry and exit gates

All tasks are NOT_STARTED. Start only in an authorized session after verifying listed dependencies. Follow [AGENTS.md](../../../AGENTS.md), update [state](../DEVELOPMENT_STATE.md) before implementation and stop after one bounded task. Exit requires every task below to be COMPLETED with actual validation evidence; entering the next phase requires authorization.

## Validation convention

Commands run from the repository root. These are **future acceptance targets**: referenced application files, scripts and tests do not exist at bootstrap. Implement the named checks as part of each task, resolve supported tool versions, and record actual commands/results in SESSION_LOG.md. Use a disposable local test database for integration tests; never production data. Tests use synthetic fixtures/mocked providers, require no paid calls and must exercise the acceptance criteria. If a command changes, update this contract and explain why. Run `python scripts/validate_workflow.py` after documentation updates as well.

## P8-T01 — Point-in-time backtest engine

- Description: Point-in-time backtest engine.
- Dependencies: P7-T04
- Implementation scope: Replay as-of universes, predictions and prices with exchange calendars and strict signal/execution timing.
- Expected deliverables: Backtest engine, dataset manifest and leakage fixtures.
- Acceptance criteria: Future predictions/prices and future universe membership cannot affect historical decisions; suspensions and delistings are visible; runs are reproducible.
- Validation commands:

```powershell
python -m pytest backend/tests/research/test_backtest.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P8-T02 — Execution costs and risk metrics

- Description: Execution costs and risk metrics.
- Dependencies: P8-T01
- Implementation scope: Model fees/slippage/liquidity/turnover and exposure limits; compute returns/drawdown against a baseline.
- Expected deliverables: Cost and risk models, result schema and deterministic fixtures.
- Acceptance criteria: Known trades reproduce expected net returns; costs worsen gross results appropriately; impossible fills are rejected; assumptions are included in reports.
- Validation commands:

```powershell
python -m pytest backend/tests/research/test_costs_risk.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P8-T03 — Paper portfolio and order simulation

- Description: Paper portfolio and order simulation.
- Dependencies: P8-T02
- Implementation scope: Implement simulated orders/fills, cash/positions and reconciliation in an isolated paper ledger; omit all live execution interfaces.
- Expected deliverables: Paper service, ledger migration and isolation tests.
- Acceptance criteria: Duplicate fills cannot double-spend; cash/positions reconcile; only simulated fills are accepted; no route or worker calls a broker order API.
- Validation commands:

```powershell
python -m pytest backend/tests/research/test_paper_ledger.py backend/tests/research/test_no_live_execution.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P8-T04 — Research API and reproducibility reports

- Description: Research API and reproducibility reports.
- Dependencies: P8-T03
- Implementation scope: Expose bounded backtest/paper results with assumptions, run lineage, limitations and comparison views.
- Expected deliverables: Research API, report artifacts and integration tests.
- Acceptance criteria: Repeated identical inputs reproduce results; errors/partial datasets are visible; every report labels results hypothetical and includes costs/versions.
- Validation commands:

```powershell
python -m pytest backend/tests/integration/test_research_api.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.
