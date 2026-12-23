# Provider configuration and approval gates (P2-T02)

Implemented offline boundary only. No concrete adapters, provider routes, credentials,
external requests or models are installed or started. Free defaults and disabled paid
flags in `.env.example` remain unchanged. Synthetic acceptance fixtures identify
themselves with `provenance.synthetic=true`; they are not market data.

## Selection and composition

Settings accept `free`/`groww` for market data, `gdelt_rss` for news, and
`ollama`/`openai` independently for analysis and embeddings. Invalid selectors,
live trading and partial paid configuration fail closed. Paid selection requires
both flags, a positive finite INR cap, and a nonblank OpenAI key or Groww access
token as applicable. An API key alone never enables a provider. Groww's concrete
authentication/scopes remain subject to P2-T04 official-contract review.

The composition root injects `Settings`, the existing `CapabilityRegistry` and
inert `Binding` objects into `ProviderFactory`. The facade implements all four
P2-T01 protocols and delegates only to the configured provider. Missing bindings
and unsupported capabilities are explicit errors. It never retries or falls back,
including after free quota exhaustion. Constructors must not perform I/O.
No application route currently composes providers; P2-T03/P2-T04 supply adapters.

The existing normalized envelope and error categories are reused. Returned
objects are revalidated, checked against registry identity and capability, and
rejected if observation/retrieval postdate the query cutoff. This is deliberately
conservative: a historical live fetch retrieved after the cutoff is ineligible.
Source/revision/synthetic fields remain intact. Contracts cannot establish that a
provider reports truthful timestamps or licensed content.

## Explicit paid run authorization

Environment settings are necessary but insufficient. A trusted caller must inject
an immutable `RunApproval` with run ID, provider scope, positive INR cap and aware
expiry, plus a `BudgetLedger` and matching run ID. Every dispatch checks approval,
scope, expiry and budget before invoking any adapter method. No approval object
is constructed from environment flags or browser input. The current task's
synthetic approvals authorize only test spies, never real expenditure.

This is an internal dependency-injection boundary, not authentication or a signed
authorization system. Trusted composition code owns settings, bindings, clock,
approvals and ledger. A future approval UI/API must authenticate the approver and
must not accept a caller-supplied approval object as proof of consent.

## Budget accounting

One shared ledger is required for every factory, provider and concurrent job in
an approved run. Before dispatch it atomically reserves the adapter's conservative
upper cost bound against the smaller settings/approval cap. Amounts are exact
integer micro-INR (six fractional places; maximum cap 999999999999 INR), independent
of Python Decimal precision. Invalid, negative, zero, nonfinite or unrepresentable
request bounds are denied. Bounds must cover all possible costs; retries require
a new facade invocation and reservation, never an internal adapter retry.

The ledger can reconcile a trusted known cost up to the reservation, including
zero. Unknown cost retains the full reservation. Duplicate settlement fails;
invalid accounting halts further requests without refunding the reservation.
A known over-bound charge is recorded and halts the run. Such an overrun means
the supplied cost bound was invalid; no local gate can undo a remote charge.

There are no verified billing receipts or real price estimators in this task, so
the facade conservatively charges the entire upper bound on success, error or
cancellation. It never infers a refund from a timeout or failed response. Future
adapters must establish enforceable bounds before paid dispatch is usable.

The ledger is process-local and nondurable. Sharing a run across processes or
reconstructing its ledger after restart would reset accounting and is unsupported.
Restarted work requires a new explicit approval/cap that accounts for prior and
uncertain expenditure. Durable/distributed budgets must precede paid workers or
resumable comparison jobs. No such workers exist in P2-T02.

## Redaction and acceptance

Credentials use `SecretStr` and are absent from representations/JSON values.
Settings loaders and facade failures raise fixed messages/stable error codes
outside raw exception handlers, retaining no sensitive exception context. Do not
log raw settings dictionaries, Pydantic validation inputs, provider payloads or
explicitly unwrapped secrets. Dependency code remains trusted.

Run from the repository root with the pinned backend environment:

```powershell
backend/.venv/Scripts/python.exe -m pytest -W error backend/tests/providers/test_configuration.py
```

The suite covers selectors, free/local defaults, every paid prerequisite,
zero-invocation denials, expiry/scope/cap checks, all four protocols, no fallback,
threaded/in-flight reservations, cancellation, retries, reconciliation, exact
accounting, malformed envelopes, point-in-time eligibility and redacted errors.
Backend tests block external DNS/connections and use only deterministic synthetic
records and credentials. No live paid acceptance applies to this task.

Production paid-provider activation prerequisite: implement and validate durable, shared budget enforcement across processes/restarts and billing reconciliation (including uncertain charges) before activation. Track this with P10-T02 budget/comparison work and the production release gates; P2-T04 mock adapters do not authorize activation. This checkpoint implements neither prerequisite.
