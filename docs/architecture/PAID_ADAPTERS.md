# Optional paid adapters (P2-T04)

Offline implementation completed under [engineering standards](../development/ENGINEERING_STANDARDS.md).
The dated [provider policy](PROVIDER_POLICY.md) separates official contracts from unresolved
permissions. Neither adapter is composed into the running application; free defaults and
all paid enablement flags remain unchanged. No SDK or dependency change was needed.

## Composition and boundaries

Reuse contracts/registry, ProviderFactory and BudgetLedger. Trusted composition supplies one
shared ledger per approved run, clocks, credentials, reviewed configuration and sender.
RunApproval gains an explicit capability set (empty by default). PaidGate checks selected
provider, enablement, call approval, credential presence, provider/capability/run scope,
expiry and both budget caps before atomic reservation. OpenAIAdapter/GrowwAdapter own this
gate, so direct calls cannot skip it. Factory requires matching settings/ledger/run and
avoids a second reservation for guarded adapters; existing contract-only bindings keep
their conservative P2-T02 gate.

PaidHttpSender requires an internal single-use dispatch context for the exact operation,
body and credential. Calling it directly or twice under one reservation is denied. Trusted
dependency injection is not a sandbox against malicious Python code/reflection or an
arbitrary injected sender; deployment must use the reviewed sender. Fixed HTTPS hosts and
paths eliminate user URL selection. TLS verification is standard, environment proxies and
redirects disabled, HTTP retries zero, no SDK. One concurrent request per shared sender,
1 MiB streamed response limit, compressed responses rejected, total gate deadline and HTTP
deadlines bound work. Owner closes the client; response cleanup runs on failure/cancellation.
Transport bypasses HTTP client request logging; never enable HTTP wire/debug logs in deployment.
No raw body or authorization header enters application diagnostics/errors.

## Analysis and cost

Only Responses text analysis with a strict summary schema is supported. Untrusted article
text is user content, never instructions/tools to execute. Requests cap UTF-8 input at
16 KiB and output at 1..32,768 tokens (default 512); store/stream false, no tools and
standard service tier. Exact configurable snapshot and reviewed price version must match;
missing/unknown/expired pricing is denied before dispatch. The sole reviewed snapshot is
deprecated: offline support does not authorize live use or automatic model replacement.

Version openai.2026-12-23.standard.v1 reserves the entire documented context token allowance
plus requested output, priced without cache discounts. This intentionally loose upper bound
avoids tokenizer dependencies and under-reserving instructions/schema overhead. It may reject
small budgets even for short prompts. Integer arithmetic rounds up to micro-INR independently
of Decimal context precision. Operator-supplied expiring all-in FX ceiling must cover fees/taxes;
there is no hardcoded market exchange-rate assumption.

Validated provider-reported token counts permit settlement to a usage-based cost upper estimate
under that configuration; input/output counts and pricing version remain in Analysis. This is
neither verified billing nor an invoice. Missing usage, malformed output, timeout, cancellation
or any ambiguous failure retains the entire reservation. No automatic billable retries,
free-to-paid fallback or model substitution. Production requires reconciliation against actual
bills and fresh rate/FX review; process-local accounting cannot ensure real-world spend limits.

## Read-only market data

Groww permits only GET /v1/live-data/quote with CASH and explicit NSE/BSE instrument mapping.
No orders, funds, accounts, token issuance/refresh or historical operations are exposed.
Credential scope itself is unverified. Entitlement requires reviewed permission/billing
references, expiry, token expiry and a positive approved subscription allocation. The allocation
is retained per dispatch; it is a conservative bookkeeping bound, not an invented per-call rate
or subscription payment. Multiple processes/accounts and other clients are not accounted for.

Price/volume/INR/exchange/symbol and epoch-ms last-trade time are normalized. Missing fields
stay missing, latency/frequency/adjustment remain unknown; this endpoint is not historical data
or a guarantee of real-time delivery. Future trade times and results unavailable at query.as_of
are rejected. Observation/retrieval uses the actual clock; no backdating to event time. Current
quote collection must use an eligible evaluation cutoff; later retrieval cannot serve an earlier
historical cutoff. Every fixture is explicitly synthetic. Conservative one/sec per shared adapter
rejects excess without waiting/retrying; account-wide quota enforcement remains a live prerequisite.

## Diagnostics, validation and recovery

provider.paid_dispatch records correlation ID, provider/operation, duration, outcome/error category,
reserved INR, usage estimate, settlement status and successful analysis model/token counts.
Denied configuration emits only stable errors; diagnose permission by checking selected provider,
flags, capability/run scope, expiry, reviewed pricing/entitlements and remaining shared budget.
Never paste credentials or raw responses. For 401/403 review permissions out of band; for 429
inspect account quotas. For malformed data compare redacted synthetic fixtures with current
official schemas. For ambiguous requests retain the bound and reconcile before a separately
approved attempt. Do not recreate ledgers/senders to evade budgets/quotas.

57 synthetic acceptance tests cover success, schema/usage/errors, direct/factory/transport
isolation, limits, exact estimates, missing usage, concurrency, timeout, cancellation, cleanup,
redaction, read-only routes and point-in-time preservation. Run:

```powershell
backend/.venv/Scripts/python.exe -m pytest -W error backend/tests/providers/test_paid_adapters.py backend/tests/providers/test_isolation.py
```

See [session evidence](../development/SESSION_LOG.md) for full regression results. Recovery:
inspect Git/status/log and preserve all files; rerun affected checks only. Hosted CI awaits
authorized publication. No live compatibility, model availability, invoice accuracy, complete
market coverage or production readiness claim. Durable shared budget enforcement, crash recovery
and billing reconciliation remain mandatory before production paid activation (P10-T02/release
gates); no storage infrastructure was added here.
