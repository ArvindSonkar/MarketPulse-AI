# MarketPulse frontend

P1-T03 implements a Next.js App Router dashboard shell with React, strict TypeScript, reusable responsive components and a typed server-mediated backend status boundary. All market, news, forecast and evaluation cards explicitly say planned/unavailable. No market data, predictions, portfolios, ingestion, models, infrastructure or trading is implemented.

## Tools and locked setup

Pinned tools: Node **24.24.0**, npm **11.21.3**. The exact Node pin is [.node-version](.node-version); root .nvmrc retains the selected 24 release line. Runtime provenance is recorded in [FOUNDATION.md](../docs/architecture/FOUNDATION.md) and [toolchain.json](../toolchain.json). Global Node 20 was not replaced. Next.js 16.5.3, React/React DOM 19.3.1, TypeScript 6.0.3, ESLint 10.17.0, Vitest 5.1.2 and Playwright 1.66.1 are pinned in package.json and package-lock.json.

The existing Windows checkout has the official Node archive extracted under ignored tmp/node. From repository root, select it for the current PowerShell process only:

```powershell
$env:PATH = (Join-Path (Get-Location) 'tmp/node/node-v24.24.0-win-x64') + ';' + $env:PATH
$env:NEXT_TELEMETRY_DISABLED = '1'
node --version
npm.cmd --version
```

On another machine, provision the exact Node/npm versions through normal permissions or a compatible version manager. Do not share node_modules between Windows and WSL/Linux. Do not reinstall an intact environment during recovery. A fresh checkout installs from the committed lock:

```powershell
npm.cmd --prefix frontend ci --no-audit --no-fund
```

npm may warn that three transitive ESLint plugins still declare older peer ranges. Next.js explicitly supports ESLint 10 in this configuration; lint and locked dry-run installation were exercised successfully. Do not use --force or --legacy-peer-deps. TypeScript 6.0.3 meets eslint-config-next's declared <6.1 peer range; latest TypeScript 7 was not selected. Use npm 11, not the unrelated npm 12 update suggested by npm notices.

## Start and stop

From repository root after environment selection:

```powershell
# Optional: start the existing backend in a separate terminal.
backend/.venv/Scripts/python.exe -m uvicorn marketpulse_api.main:create_app --factory --host 127.0.0.1 --port 8000
# Frontend dev server: http://127.0.0.1:3000
npm.cmd --prefix frontend run dev
```

Stop each with Ctrl+C. Production smoke use: npm.cmd --prefix frontend run build, then npm.cmd --prefix frontend start. All commands bind loopback. No container or external provider needs to start. A missing backend produces an unavailable status while the dashboard remains usable.

## Configuration and API boundary

Copy [frontend/.env.example](.env.example) to ignored frontend/.env.local only when changing local configuration. BACKEND_API_BASE_URL is server-only and defaults to http://127.0.0.1:8000. Never prefix it with NEXT_PUBLIC_, include credentials, or copy backend secrets into frontend configuration. Root .env is not implicitly loaded by frontend npm scripts. The older shared NEXT_PUBLIC_API_BASE_URL placeholder is reserved and unused by this shell.

Browser -> same-origin GET /api/backend-status -> server-only transport -> fixed FastAPI /health and /ready. The browser never receives the upstream URL, headers, dependency details, raw errors or credentials. No CORS change is needed. Neither query strings nor browser-supplied destinations configure upstream access. URL configuration permits only a plain origin, HTTPS or loopback HTTP; credentials, paths, query strings and fragments are rejected before fetching. This configurable origin is trusted operator configuration, not user input. Redirects are refused, credentials omitted, responses uncached, each upstream body capped at 16 KiB, and upstream requests share a three-second deadline. The browser has a five-second deadline and cancels on unmount.

| Condition | Same-origin result | Interface |
| --- | --- | --- |
| Valid health and ready | 200, connected plus service_only/required_dependencies scope | Backend connected; scope explained |
| Valid health and readiness 503 | 503, degraded/not_ready | Backend not ready |
| Missing/stopped/slow backend or invalid response/config | 503, unavailable plus allowlisted reason | Backend unavailable; manual retry |
| Browser request fails | Generic local error state | Backend unavailable; manual retry |

Status is a snapshot on page load or manual Check connection, not continuous monitoring. Starting a backend does not itself refresh an already open page. Refresh the check to observe recovery. Readiness only describes the service skeleton or registered checks; it never claims market data availability. No raw exception text appears in the UI. Only server.ts reads BACKEND_API_BASE_URL and imports server-only; contracts.ts and client.ts contain the browser boundary. Future authenticated APIs require their own authorization design.

## Validation

From repository root with Node 24/npm 11 on PATH:

```powershell
npm.cmd --prefix frontend ci --dry-run --ignore-scripts --no-audit --no-fund
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run test:e2e
python scripts/check_frontend_backend.py
python scripts/validate_workflow.py
python scripts/validate_foundation.py
```

The dry run checks manifest/lock consistency without reinstalling packages. 29 offline Vitest cases exercise typed payloads, unsafe configuration, fixed endpoints, HTTP/schema failures, redaction, size limits and timeout signals. Seven browser tests use the production build, synthetic loopback protocol fixture and existing Microsoft Edge: desktop/mobile layout, keyboard navigation, loading, retry/recovery, unavailable/malformed/slow backends and client errors/timeouts. No browser download was needed here. On another system install an approved Playwright browser separately, then set PLAYWRIGHT_CHANNEL=chromium; default channel is msedge. Browser tests require ports 3100 and 18100 free and refuse to reuse existing servers. Generated traces/screenshots remain in ignored test-results/.

The stdlib smoke script requires the existing backend/.venv and production frontend build. It launches real Next.js/FastAPI on ephemeral loopback ports, tests health, missing required checks, outage/recovery, invalid configuration redaction and absence of server markers in HTML/client assets, then stops all children in finally. It does not start a database. Windows sandbox process cleanup may need normal escalation: a first Playwright run passed but stalled during cleanup; do not leave test servers running or terminate unrelated processes. Full Linux, hosted CI, screen-reader and production security validation remain future work.

## Next boundary

Follow [HANDOVER.md](../docs/development/HANDOVER.md) for actual evidence and the next task. Preserve backend source and both lockfiles. P1-T04 infrastructure must be separately authorized; do not start it as part of frontend validation. No automatic commit or push.
