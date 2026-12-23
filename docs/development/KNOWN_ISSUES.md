# Known issues and limitations

| ID | Observation | Impact and next action | State |
| --- | --- | --- | --- |
| KI-001 | Git initially reports dubious ownership because sandbox and directory owner differ. | Use `git -c safe.directory=C:/Users/arso0922/Desktop/MarketPulse/MarketPulse-AI <command>` for this inspected path. No global setting changed. | Workaround verified |
| KI-002 | Initial checkpoint is c074cf9a14ff621984add09442000529e432d3d4 on main; remote main matched at P1-T02 checkpoint preparation. | The user explicitly authorized the completed P1-T02 commit and normal push. Inspect Git history and remote refs for the resulting hash; preparation notes do not prove publication. | History recovered |
| KI-003 | npm.cmd fails with EPERM under sandbox but the approved outside-sandbox version check returned 10.8.2 in P1-T01. | Diagnosed as sandbox-specific; no ACL or global configuration changed. Use normal approval mechanisms for future required npm commands. P1-T03 isolated npm 11.21.3 works; the historical global npm remains unchanged. | Diagnosis verified; sandbox restriction remains |
| KI-004 | docker, psql, redis-server, ollama, gh and py still absent from PATH in P1-T01. | Installation outside PATH is unknown. Provision only the tools needed by later tasks; Docker/Compose and Linux services are P1-T04 prerequisites. | Inventory reverified; future provisioning |
| KI-005 | Global Node v20.20.2/Python 3.10.6 remain unchanged; isolated backend CPython 3.13.18/uv 0.14.0 now work. | Use backend/.venv for backend checks; global Python remains sufficient for repository validators. Isolated Node 24.24.0/npm 11.21.3 now work under tmp/node; frontend/.node-version and package-lock.json are preserved. | Backend/frontend tooling verified |
| KI-006 | Provider terms, licenses, quotas, data quality and Nifty 500 history availability are unverified. | Verify current primary documentation before live integrations. Store provenance and honor retention/redistribution limits. | Decision deferred to P2/P3 |
| KI-007 | Minimal backend/settings/health/readiness and tests exist; the responsive frontend shell now exists, but providers, database adapters and CI do not. | Default readiness is service_only; required dependency names without registered adapters return 503. Paid/live configuration is rejected, but future provider budget accounting is not implemented. | Explicit skeleton boundary |
| KI-008 | uv 0.14.0 installed under ignored tmp/tooling; uv-managed CPython 3.13.18 under tmp/python; backend/.venv and uv.lock created. | Optional Windows registry registration was denied; explicit paths work. An initial uv cache write warning did not prevent later locked offline sync/check. No global runtime was replaced. | Provisioning verified |
| KI-009 | WSL2 Ubuntu exists; its Docker integration remains unavailable. Rancher Desktop WSL Engine and Windows forwarding are verified. | Use the documented Windows CLI workflow; native Ubuntu integration needs explicit setup and verification if later required. No worker implemented. | Optional platform limitation |
| KI-010 | Recovered P1-T02 first passed 33 tests but failed Ruff formatting and used Starlette's deprecated httpx fallback. | Formatted three files and replaced httpx with httpx2 2.18.1; tests pass with warnings treated as errors, lint/format and strict types pass. | Resolved; evidence in SESSION_LOG.md |
| KI-011 | P1-T02 is verified on Windows x86-64 only; no actual database/Redis check adapter exists. | Linux/full-stack verification belongs to later tasks. Readiness hooks are bounded async extension points, not proof of external service availability. | Integration deferred |
| KI-012 | ESLint 9 was EOL; P1-T03 uses ESLint 10.17.0 with Next.js 16.5.3. Three transitive plugins still declare older peer ranges. | Official Next.js docs support this combination; lint and npm ci dry run pass. Keep lockfile and use npm 11 without force/legacy-peer-deps; recheck upstream compatibility on updates. | Non-blocking upstream metadata warning |
| KI-013 | First Playwright run passed all scenarios but sandbox Windows process cleanup stalled. | Verified owned servers were stopped via escalation; final run outside sandbox passed and stopped automatically. Never leave temporary servers running or kill unrelated processes. | Resolved with normal process permissions |
| KI-014 | Frontend verified on Windows with existing Microsoft Edge only; status is a manual/page-load snapshot. | Linux/other browsers, comprehensive accessibility, CI and production auth/security remain future work. The UI is a shell with planned features, not market research functionality. | Explicit validation boundary |
| KI-015 | Original missing Docker blocker resolved by user-provisioned Rancher Desktop Moby. | Windows CLI 29.9.3-rd / Linux Engine 29.9.2 / Compose v5.7.0/default context verified. Normal approved Windows permissions needed for named pipe. No socket ACL or daemon/firewall changes. | Resolved for P1-T04 |
| KI-016 | P1-T04 Linux/amd64 image startup, auth, health, Windows/Rancher-WSL networking and restart/recreation persistence now pass. MLflow remains local-only without login and uses SQLite. | Production auth/TLS/backups, image scanning, application adapters and other platforms remain outside P1-T04. | Explicit validation boundary |
| KI-017 | Prepared internal-only Docker network prevented actual host port publication despite healthy containers. | Corrected to project bridge with explicit/default loopback binding; disposable tests stay internal. Checker now validates active mappings and host protocols. | Resolved; regression covered |
| KI-018 | Five-second MLflow test HTTP deadline timed out after restart. | Bounded 15-second request deadline with endpoint-specific redacted diagnostics, no automatic retries; isolated restart/recreation test subsequently passed. | Resolved for local acceptance |

No blocker currently identified for completed P1-T02/P1-T03/P1-T04. Ignored local infrastructure credentials were generated without output; no provider credentials, paid providers or AI models were used. Public package/interpreter downloads and loopback-only service smoke tests were performed; there were no external application/provider calls. See [FOUNDATION.md](../architecture/FOUNDATION.md) for sources and provenance. Ignore patterns do not replace reviewing staged content. Preserve concrete failures and resolution evidence in the session log.

## P1-T05 completion - 2026-12-22

Local shared runner PASS: 16 stdlib tests/seven policy mutations; 33 backend tests/lint/format/mypy; 29 frontend tests/lint/typecheck/production build; CI/static/workflow/foundation validation. Phase 01 5/6. Hosted Linux run pending until authorized publication, explicitly allowed by contract. No paid access, container/volume changes, commit/push or P1-T06. Existing application source/locks preserved. Initial documentation edit hit Windows encoding error; resumed with explicit UTF-8 before implementation.

## P1-T06 completed / Phase 01 closure

Final live fresh dotenv configuration and actual postgres/redis outage/recovery exit 0: 2 passed in 19.11s. All services restored, volumes preserved, no model/provider calls. Shared runner and live infrastructure checker PASS. Optional pytest cache disabled and unique workspace basetemp resolved shared Windows permission failures without ACL changes. Phase 01 6/6 COMPLETED; Phase 02 entry ready but unauthorized. Runbook documents migration entry boundary (P3-T01), Windows driver threading and local-only security limits. No commit/push.

## P2-T01 completion - 2026-12-23

23 synthetic contract cases PASS. Shared runner exit 0: 57 backend tests/one explicit live skip, lint/format/mypy, 16 stdlib tests, frontend 29 tests/lint/typecheck/build, CI/repository validators. No blocker; point-in-time helper conservatively uses observed/retrieved timestamps, not event date. Actual provider semantics/licensing and authorization remain later tasks. No new dependencies, API calls, models, infrastructure operations, commit/push or P2-T02. Phase 02 1/4 IN_PROGRESS; P2-T01 COMPLETED.

## P2-T02 limitations - 2026-12-23

No acceptance blocker. Budget accounting is process-local/nondurable; all concurrent requests in one approved run must share a ledger. Reusing an approval with a fresh ledger after restart or across independent workers is unsupported. Durable/distributed accounting must precede paid workers/comparisons. Trusted composition owns approvals, clock, bindings and upper cost bounds; no real billing receipts or authentication UI exists. The factory conservatively retains upper bounds on all outcomes. Concrete adapter permissions/credentials/prices remain future review. No actual paid integration is activated. Earlier skeleton-only provider/settings notes are superseded by P2-T01/P2-T02; free defaults remain unchanged.

Production paid-provider activation prerequisite: implement and validate durable, shared budget enforcement across processes/restarts and billing reconciliation (including uncertain charges) before activation. Track this with P10-T02 budget/comparison work and the production release gates; P2-T04 mock adapters do not authorize activation. This checkpoint implements neither prerequisite.

## P2-T03 deployment limitations

Offline acceptance passes, not live interoperability. Alpha Vantage intended-use/redistribution entitlement unresolved; no publisher RSS feed approved. Keep both disabled pending documented permission. Installed Ollama model/license and cloud-disabled server verification pending; no downloads. No complete NSE/BSE/Nifty 500 coverage or daily close-time guarantee. News batches require collect(); the single-envelope contract returns first item. Strict older wire readers require coordinated deployment for additive metadata fields. Per-transport quota is nondurable and must not reset source allowance across runs/processes; no automatic reset. HTTP TLS/SNI and provider schemas need separately authorized live smoke tests. Existing process-local paid accounting limitation and durable shared billing prerequisites remain. No Redis caching/database persistence added.

## P2-T04 limitations - 2026-12-23

No offline acceptance blocker. Live API/TLS interoperability remains unverified. Reviewed OpenAI
snapshot gpt-4.1-mini-2025-04-14 is deprecated; a fresh model/availability/versioned-price review
is required before live use, never automatic substitution. Explicit all-in currency/fee/tax
ceiling is operator input, not a verified market rate. Provider-reported token counts produce
an estimated charge, not a reconciled invoice. Full-context reservation is deliberately loose
and can deny otherwise cheap requests. No safe configuration means no dispatch.

Groww account entitlements, current subscription price, intended-use/redistribution/retention
permission and read-only credential scope remain unresolved. Only mapped NSE/BSE CASH quotes
exist offline; no history, derivatives, account or trading support. Subscription allocations
are bookkeeping bounds, not per-request prices or subscription purchases. Real-time delivery
and complete market coverage are not established. Positive permission references alone do
not establish a license. All live bindings remain absent.

Accounting/quotas remain process-local and nondurable. One ledger must cover the approved run;
one shared adapter/client per credential is required, but other processes/clients remain
unaccounted for. Do not restart a spent approval or recreate clients to reset limits. Durable
shared enforcement, crash recovery and billing reconciliation are mandatory before production
paid activation; track with P10-T02 and production release gates. Trusted Python composition
is not a malicious-code sandbox. Synthetic offline success establishes neither permission
nor production billing safety. Earlier P2-T02 statements deferring concrete adapters are
superseded by P2-T03/P2-T04. Existing free-source/model restrictions remain unchanged.
