# MarketPulse AI master plan

## Vision and actual baseline

Build a reproducible market intelligence and research platform connecting global news and events to Indian NSE/BSE stock behavior. Begin with a versioned Nifty 500 universe. Produce calibrated probabilistic predictions with horizons, timestamps, confidence and provenance; evaluate matured outcomes and use supervised learning to test improvements over time.

The current baseline contains the documentation workflow, scaffold and minimal FastAPI/settings/health/readiness backend with offline tests. Provider boundaries/adapters are offline-tested; ingestion, persistence and market-intelligence workflows below remain PLANNED. [Foundation decisions](../architecture/FOUNDATION.md) select Node 24/npm 11 and CPython 3.13/uv; the backend now pins CPython 3.13.18/uv 0.14.0 with a dependency lock. P1-T03 adds the responsive Next.js shell and server-mediated typed connectivity check with Node 24.24.0/npm 11.21.3 and locked dependencies. P1-T04 local infrastructure is validated; Linux workers remain future work. Completion requires actual deliverables and executed acceptance evidence. Self-learning means governed supervised retraining on verified labels, never uncontrolled autonomous production changes.

## Required capabilities and phase ownership

| Requirement | Planned phases |
| --- | --- |
| Global news monitoring using GDELT and RSS | 02, 03, 04 |
| NSE/BSE security identity and initial Nifty 500 universe | 02, 03 |
| Historical market data and corporate-action-aware processing | 03, 05, 08 |
| AI-powered news/event analysis and stock mapping | 04 |
| Historical event retrieval using pgvector | 03, 04 |
| Probabilistic forecasts with horizon and provenance | 05 |
| Automated outcome evaluation and label maturity | 06 |
| Continuous supervised model retraining | 07 |
| Champion-challenger validation, model versioning and rollback | 07 |
| Backtesting and paper trading | 08 |
| User dashboard for research and observability | 09 |
| Free and paid provider implementations and configuration switching | 02 |
| Controlled free versus paid comparison experiments | 10 |
| Scheduled automation, monitoring and recovery | 11 |
| Deployment, security, backup and production acceptance | 12 |

Zero additional subscription cost is the default. Automated real-money trading is prohibited in every phase.

## Planned architecture

```mermaid
flowchart LR
  Sources[Permitted market data and global news] --> Providers[Provider interfaces and policy gates]
  Providers --> Ingest[Celery ingestion and normalization]
  Ingest --> Store[PostgreSQL and pgvector]
  Store --> News[News analysis and historical retrieval]
  News --> Features[Point-in-time features]
  Features --> Predict[Versioned probability models]
  Predict --> Store
  Store --> Evaluate[Matured outcome evaluation]
  Evaluate --> Train[Supervised training and challenger checks]
  Train --> Registry[MLflow registry and approved promotion]
  Registry --> Predict
  Store --> Research[Backtest and paper-only ledger]
  Store --> API[FastAPI read and research APIs]
  API --> UI[Next.js dashboard]
  Redis[Redis queues and cache] --> Ingest
```

### Service boundaries

- **Frontend:** Next.js, React and TypeScript; server-mediated API access and no provider secrets in browser bundles. Begin after a verified foundation task, not during bootstrap.
- **Backend:** Python/FastAPI for validated APIs, provider selection, prediction queries and research operations. Use explicit schemas and migration-managed storage.
- **Workers:** Celery with Redis for scheduled ingestion, enrichment, prediction, evaluation and retraining. Tasks must be idempotent, retryable with bounded backoff, observable and safe to replay.
- **Database:** PostgreSQL for relational provenance and append-only prediction/outcome records; pgvector for licensed event embeddings. Redis is transient transport/cache, never the sole durable source of truth.
- **ML:** scikit-learn preprocessing, metrics and calibration; XGBoost and LightGBM candidates; MLflow experiment tracking, artifact metadata, model registry and controlled promotion/rollback. Model artifacts remain outside Git.
- **Analysis:** local Ollama as the default LLM route; optional OpenAI adapter behind paid gates. Missing local models produce a clear unavailable/degraded state, not an automatic paid fallback. LLM text is untrusted input and cannot execute code or trigger orders.
- **Providers:** permitted free market data, GDELT and publisher-permitted RSS; optional Groww for approved market-data access. Separate market data, news, text analysis and embeddings interfaces, with normalized records and capability metadata.
- **Operations:** Docker for a reproducible local service stack, GitHub Actions for offline checks and later approved deployment. Verify exact versions, provider terms and platform support during the implementing task; this document makes no claims about current vendor prices, availability or rights.

### Repository layout

`backend/` contains the src/marketpulse_api package, tests, pyproject.toml and uv.lock. `frontend/` contains the App Router shell, server-mediated status route, typed API boundary, tests and npm lockfile. `infra/` contains the verified P1-T04 manifest/configs/runbooks with Rancher Desktop runtime/network/persistence acceptance. `.github/workflows/` contains P1-T05 offline CI; P1-T05 hosted execution succeeded. `docs/architecture/` holds foundation decisions; `docs/development/` holds the workflow; `scripts/` contains repository validators. Migrations and domain APIs remain planned. Keep source, locks, migrations and synthetic fixtures in Git; keep feeds, private data, environments, database volumes and model binaries out.

### Data flow and domain entities

1. Version a security master with exchange symbol, stable identity, aliases, sector, valid-from/to dates, corporate actions and universe membership history. Preserve delisted securities where permitted to reduce survivorship bias.
2. Capture market bars, trading sessions and news with source ID, source event/publication time, ingestion time, license/retention classification, revision and content hash. Deduplicate without erasing provenance.
3. Normalize events, entity links and sentiment with extraction/model versions and uncertainty. Store licensed text/embeddings only for permitted retention periods. Store links/metadata where full-text storage is not allowed.
4. Build immutable feature snapshots using only data available as of prediction time. Retrieval excludes future events and restricts by embedding schema/version.
5. Persist predictions with security, as-of time, target horizon, target definition, probability distribution, feature hash, data/provider versions and model version. Separate forecast probabilities from human-readable explanations.
6. Mature outcomes only after the relevant exchange session and data-finality rules. Track missing/suspended securities and corrections explicitly. Append label versions rather than silently rewriting original predictions.
7. Train on frozen, versioned datasets with chronological splits, embargo/purge where horizons overlap, and strict separation of tuning and final holdouts. Record metrics, seeds, code revision, dependencies and source manifests.
8. Promote challengers only after documented calibration, quality, stability and risk gates. Retain the previous champion and rollback route; never allow a worker to promote itself merely because training succeeded.
9. Use point-in-time predictions in cost-aware backtests and a separate paper-only ledger. Paper activity must have no path to live broker order execution.

## Modeling and evaluation principles

Start with explicit baselines and target definitions before complex models. Report Brier score/log loss, calibration, discrimination, coverage and performance by horizon/sector/regime; record sample sizes and uncertainty. Compare against naive baselines. Time splits, corporate actions, exchange holidays, revisions and survivorship bias are first-class concerns. Deterministic synthetic fixtures validate mechanics; real-world predictive value requires separately documented datasets and experiments and is never guaranteed.

Backtests must model fees, slippage, liquidity constraints and executable timing without future information. Paper results are hypothetical. Train only on matured verified labels; protect against poisoning, duplicate labels and feedback loops. Drift may trigger retraining but cannot bypass promotion checks.

## Provider and cost policy

Provider selection must be configuration based, capability checked and fail closed. Default selectors are `free`, `gdelt_rss` and `ollama`; adapters exist offline, but live application integrations remain disabled. Paid selection requires the paid enable flag, an explicitly approved run, a positive budget limit and required credentials. Network checks must be mocked in CI. Free quota exhaustion causes delay, a visible degraded state or another permitted free source, never billing.

Budget enforcement must occur before dispatch: reserve estimated cost for in-flight work, reject requests that would exceed the approved cap, and reconcile actual/uncertain spend conservatively, including retries and concurrent jobs. Stop a comparison at its cap; approval must never imply unlimited spending. P2-T02 now implements process-local atomic reservations and conservative accounting. Durable/distributed comparison accounting remains P10-T02 work; the example configuration keeps paid access disabled.

Implement both free and paid adapter contracts using offline mocks first. Verify provider licensing, redistribution, automation permissions, rate limits and credential scopes before live ingestion. Do not assume free data offers complete Nifty 500 history. Cost comparisons must use matched time windows, stock universes, inputs, caches, budgets and provider/model versions; count failures and missing coverage as well as quality, latency and cost. Local compute/electricity/storage and existing connectivity can still incur costs; zero subscription default is not a claim of zero resource consumption.

## Security, privacy and operations

Use typed validated configuration; secrets stay server-side and outside Git. Never commit private portfolio/account data. Restrict outbound requests, sanitize fetched text, defend against prompt injection, and cap payload sizes/timeouts. Apply authentication/authorization to exposed services before deployment; database and monitoring endpoints must not be publicly exposed by default. Provide redacted logs, audit trails for promotions and experiments, backup/restore verification and retention/deletion controls.

No real-money order placement is permitted. A trading mode or flag must never unlock it; the implementation must omit live execution adapters entirely. Paid network actions require explicit user approval even if credentials are already present.

## Development and delivery constraints

Follow AGENTS.md and persist state before tasks and after checkpoints. All tasks have an ID, dependencies, bounded scope, deliverables, acceptance criteria, validation commands, status and blockers. Work one task at a time, validate it, update records, and stop at its boundary. Never automatically enter the next phase. Existing changes are preserved, commits require authorization, pushes require explicit approval, and history is never rewritten.

P0-T01 established documentation; P1-T01 added only scaffold/decisions. P1-T02 adds the minimal backend with locked dependencies, without providers/ML/infra/frontend. P1-T03 adds the frontend shell and connectivity boundary; P1-T04 adds the validated local infrastructure stack. Later tasks remain NOT_STARTED; the tracker records current statuses. Future task commands are targets that implementing agents must make executable and revise with reasons if architecture changes. No AI model download, paid API call or subscription purchase is needed for foundation work.

## Verification strategy and definition of done

Each task has focused offline acceptance checks plus relevant integration checks where needed. Test realistic failure modes, idempotence, authorization, leakage and rollback rather than mirroring code. Live provider smoke checks are separately approved and never required for default offline CI. Track fixtures, versions and commands so another session can repeat the evidence.

A task is COMPLETED only when deliverables exist, acceptance checks ran successfully, relevant regressions are addressed, and phase/tracker/state/handover/log agree. Required failures mean FAILED_VALIDATION; missing external prerequisites mean BLOCKED. A production claim additionally requires restoration drills, security review, operating runbooks and documented limitations. Bootstrap validation proves documentation consistency only, not application correctness.

Phase 01 closure: P1-T06 COMPLETED with authenticated service readiness and real outage/recovery acceptance. Phase 01 COMPLETED (6/6). See [local runbook](../architecture/LOCAL_DEVELOPMENT.md). P2-T01 contracts/registry are COMPLETED; Phase 02 COMPLETED (4/4, offline scope). P2-T02 COMPLETED; P2-T03 COMPLETED offline; P2-T04 COMPLETED offline; P3-T01 requires separate authorization. P1-T05 hosted run 51048583498 independently confirmed SUCCESS.

P2-T01 adds offline typed provider contracts, provenance/time/availability envelopes, capability registry and synthetic tests. No concrete provider adapters or external calls exist.

P2-T02 adds typed selectors, an injected provider factory, explicit scoped/expiring run approvals, exact atomic budget reservations and redacted failures. Free/local defaults remain unchanged. See [configuration architecture](../architecture/PROVIDER_CONFIGURATION.md). No concrete adapters, external provider calls or paid activation.

Production paid-provider activation prerequisite: implement and validate durable, shared budget enforcement across processes/restarts and billing reconciliation (including uncertain charges) before activation. Track this with P10-T02 budget/comparison work and the production release gates; P2-T04 mock adapters do not authorize activation. This checkpoint implements neither prerequisite.

All future tasks must follow [permanent engineering standards](ENGINEERING_STANDARDS.md), proportionately to scope. P2-T03 is COMPLETED offline; no live calls or paid activation.

P2-T03 adds offline adapters and bounded injected transport; source entitlement/live verification remain explicit deployment prerequisites. See [provider policy](../architecture/PROVIDER_POLICY.md) and [adapter design](../architecture/FREE_ADAPTERS.md). Earlier no-adapter statements are historical checkpoint descriptions.

P2-T04 completes optional offline OpenAI/Groww adapters with capability-scoped direct dispatch gates, exact atomic reservations, versioned estimates and synthetic isolation tests. No paid activation or live provider requests. See [paid adapter design](../architecture/PAID_ADAPTERS.md). Durable shared budgets, crash recovery and billing reconciliation remain production prerequisites. Phase 03 remains NOT_STARTED.
