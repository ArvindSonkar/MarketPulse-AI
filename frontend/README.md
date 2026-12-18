# Frontend boundary

Status: scaffold only; no application, package manifest, dependencies or build exists. Initialization belongs to **P1-T03**.

The planned Next.js App Router / React / TypeScript UI presents stock/news research, forecast probabilities and lineage, outcome evaluation, backtests and paper portfolios. Use the FastAPI API boundary; keep database and provider credentials on the server. Render fetched news as untrusted content and preserve loading/error/stale states. No real-money order controls are permitted.

Use Node.js **24.x** and **npm 11.x** as selected in [toolchain.json](../toolchain.json) and [.nvmrc](../.nvmrc). At P1-T03, resolve a current patched runtime and compatible supported Next.js/React/TypeScript versions, then record exact tool versions and commit package.json/package-lock.json. Subsequent installs use npm ci. Do not install or initialize from this placeholder.

Windows and WSL have separate dependency trees: do not share node_modules between them. On PowerShell use npm.cmd to avoid execution-policy ambiguity. .nvmrc is a version selector, not proof of a runtime installation; nvm-windows users must explicitly select the verified version rather than assuming automatic .nvmrc handling.

See [foundation decisions](../docs/architecture/FOUNDATION.md), [master plan](../docs/development/MASTER_PLAN.md) and [Phase 01](../docs/development/phases/PHASE_01.md). There is no start/lint/typecheck/build command yet.
