# Permanent engineering standards

These requirements apply to every development session, proportionately to its authorized
task. They do not authorize unrelated features, infrastructure or refactoring. Record
significant decisions, exceptions, technical debt and recovery instructions in existing
architecture/development records. Completion requires evidence, not design intent.

## Maintainability

Apply SOLID, DRY, KISS and separation of concerns. Prefer composition, dependency
injection, strict types and explicit interfaces. Keep modules independently testable;
split oversized functions/classes/files at meaningful responsibility boundaries. Avoid
unnecessary patterns, abstractions, dependencies and microservices. Centralize configuration
and explain non-obvious constants. Use clear names, document decisions and preserve backward
compatibility where practical. Provider-specific behavior belongs inside adapters.

## Debugging and observability

Use structured logs with stable event names and correlation/execution IDs. Record provider,
operation, latency, outcome and stable error category where applicable. Distinguish invalid
configuration, network failure, timeout, quota, malformed data and unsupported capability.
Provide actionable recovery documentation. Preserve safe diagnostic context and exception
chaining only when it cannot expose credentials or payloads; sanitize at external boundaries.
Never log keys, authorization headers or sensitive raw data. Avoid duplicate/noisy logs.

## Cost and performance

Free-first defaults and explicit paid authorization are mandatory; never fall back to paid.
Avoid duplicate requests/analysis; use incremental processing, deduplication, batching and
caching when justified. Cache identity must include relevant provider/model/input/configuration
versions and preserve freshness and point-in-time semantics. Bound concurrency, resource use,
queues, prompts and input/output sizes. Track usage, latency and cost where applicable.
Potentially billable retries require authorization/budget safeguards. Measure performance
before claiming improvement; compare paid services against measurable free alternatives.

## Reliability and recovery

Use explicit network deadlines, bounded retries only for transient failures, provider quotas,
Retry-After, and exponential backoff/jitter where appropriate. Never retry permanent errors.
Preserve cancellation and resource cleanup. Make repeated operations idempotent where applicable.
Fail safely instead of fabricating values. Preserve infrastructure volumes and development data.
Document troubleshooting, interruption checkpoints and exact recovery commands.

## Security and integrity

Validate external inputs/responses; use least privilege and secure defaults. Prevent unsafe
URL fetching and XML entity attacks. Treat news and model output as untrusted data, never
instructions to execute. Preserve source, revisions and timezone-aware timestamps. Prevent
look-ahead bias; distinguish stale, missing, unsupported and synthetic values. Respect source
licensing, attribution, retention and redistribution permissions. Public access is not a license.

## Upgrades and extensibility

Keep adapters replaceable and contracts versioned when necessary. Record architecture decisions
and reproducible configuration/model versions. Persistent changes need migration and rollback
strategies. Isolate experiments; maintain known limitations and troubleshooting records.

## Quality gates

Use deterministic offline fixtures for success, failure and edge cases, including timeouts,
rate limits, malformed data, cancellation, redaction and authorization boundaries. Preserve
regressions; never weaken tests to obtain a pass or claim unexecuted checks. Follow task
acceptance commands plus applicable lint, formatting, strict types and repository/CI validators.

## Financial/model quality in future phases

Track prediction accuracy/calibration, freshness/provenance, paper returns after transaction
costs, maximum drawdown/downside risk, model versions/reproducibility, cost per prediction and
article, cache hit ratio, provider latency, free-versus-paid quality/cost and estimated-versus-actual
billing. Apply these in phases 05-10 and production acceptance, not as new P2-T03 features.
Durable shared budget enforcement and billing reconciliation remain prerequisites for production
paid activation. Process-local P2-T02 accounting does not satisfy that production requirement.
