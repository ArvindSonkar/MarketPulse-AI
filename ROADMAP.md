# Roadmap

The documentation bootstrap, repository scaffold and minimal FastAPI/settings/health/readiness service and responsive Next.js shell, plus the validated local infrastructure stack, are implemented. Phase 01 is COMPLETED; Phase 02 is COMPLETED (4/4, offline scope); phases 03-12 remain NOT_STARTED. No market-intelligence feature exists yet. Each phase is gated by verified dependencies and session scope; agents stop after one bounded task and never automatically start the next phase. See the [task tracker](docs/development/TASK_TRACKER.md) for individual status and the [master plan](docs/development/MASTER_PLAN.md) for requirements.

| Phase | Planned outcome | Tasks | Status | Specification |
| --- | --- | --- | --- | --- |
| 01 | Project foundation (6/6 tasks complete) | 6 | COMPLETED | [Tasks](docs/development/phases/PHASE_01.md) |
| 02 | Free and paid provider abstraction (4/4 offline) | 4 | COMPLETED | [Tasks](docs/development/phases/PHASE_02.md) |
| 03 | Database and data collection | 4 | NOT_STARTED | [Tasks](docs/development/phases/PHASE_03.md) |
| 04 | News intelligence and stock mapping | 4 | NOT_STARTED | [Tasks](docs/development/phases/PHASE_04.md) |
| 05 | Prediction engine | 4 | NOT_STARTED | [Tasks](docs/development/phases/PHASE_05.md) |
| 06 | Prediction outcome evaluation | 4 | NOT_STARTED | [Tasks](docs/development/phases/PHASE_06.md) |
| 07 | Continuous self-learning | 4 | NOT_STARTED | [Tasks](docs/development/phases/PHASE_07.md) |
| 08 | Backtesting and paper trading | 4 | NOT_STARTED | [Tasks](docs/development/phases/PHASE_08.md) |
| 09 | Frontend dashboard | 4 | NOT_STARTED | [Tasks](docs/development/phases/PHASE_09.md) |
| 10 | Free vs paid comparison | 4 | NOT_STARTED | [Tasks](docs/development/phases/PHASE_10.md) |
| 11 | Automation and monitoring | 4 | NOT_STARTED | [Tasks](docs/development/phases/PHASE_11.md) |
| 12 | Production readiness | 4 | NOT_STARTED | [Tasks](docs/development/phases/PHASE_12.md) |

P1-T01 establishes layout/decisions and P1-T02 adds the minimal backend. P1-T03 adds the validated dashboard shell and server-mediated connectivity boundary. **P1-T04: Local infrastructure stack** is COMPLETED with runtime/network/persistence validation on Rancher Desktop Moby. **P1-T05: Offline CI and quality checks** is COMPLETED locally; P1-T05 hosted execution succeeded. Provider integrations come later and remain free by default. Production readiness does not imply deployment authorization.

P1-T05 offline CI COMPLETED with local acceptance; hosted run successful. P1-T06 COMPLETED; P2-T01 COMPLETED; P2-T02 COMPLETED; P2-T03 COMPLETED offline; P2-T04 COMPLETED offline; P3-T01 requires separate authorization.

Phase 01 closure: P1-T06 COMPLETED with authenticated service readiness and real outage/recovery acceptance. Phase 01 COMPLETED (6/6). See [local runbook](docs/architecture/LOCAL_DEVELOPMENT.md). P2-T01 COMPLETED; Phase 02 COMPLETED (4/4, offline scope). P2-T02 COMPLETED; P2-T03 COMPLETED offline; P2-T04 COMPLETED offline; P3-T01 requires separate authorization. P1-T05 hosted run 51048583498 independently confirmed SUCCESS.

P2-T02 adds typed selectors, an injected provider factory, explicit scoped/expiring run approvals, exact atomic budget reservations and redacted failures. Free/local defaults remain unchanged. See [configuration architecture](docs/architecture/PROVIDER_CONFIGURATION.md). No concrete adapters, external provider calls or paid activation.

P2-T03 implements offline-tested free market/GDELT/RSS/Ollama adapters and secure injected transport. All live integrations remain disabled; source permissions, installed models and live compatibility are unverified. See [provider policy](docs/architecture/PROVIDER_POLICY.md), [adapter design](docs/architecture/FREE_ADAPTERS.md) and [engineering standards](docs/development/ENGINEERING_STANDARDS.md). Earlier no-adapter statements describe prior checkpoints.

P2-T04 completes optional offline OpenAI/Groww adapters with capability-scoped direct dispatch gates, exact atomic reservations, versioned estimates and synthetic isolation tests. No paid activation or live provider requests. See [paid adapter design](docs/architecture/PAID_ADAPTERS.md). Durable shared budgets, crash recovery and billing reconciliation remain production prerequisites. Phase 03 remains NOT_STARTED.
