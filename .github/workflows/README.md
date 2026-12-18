# CI boundary

Status: scaffold only; this directory contains no executable workflow. CI implementation belongs to **P1-T05**.

The planned GitHub Actions pipeline uses Linux runners, the selected Node.js/Python lines from [toolchain.json](../../toolchain.json), locked dependencies, backend offline tests, frontend lint/typecheck/build, and both documentation validators. Pin action revisions and exact tool versions when creating the workflow. Use least permissions and synthetic fixtures/mocked providers, without paid API credentials, live market access or deployment jobs.

The foundation validator's default mode remains usable after applications are initialized. Its --scaffold-only option verifies the historical P1-T01 boundary and must not become a permanent CI restriction on later source files.

No hosted workflow has run. Configure CI cost/usage limits before enabling hosted checks; local validation remains available without a subscription. Publishing or deployment requires separate authorization.

See [foundation decisions](../../docs/architecture/FOUNDATION.md) and [Phase 01](../../docs/development/phases/PHASE_01.md).
