# MarketPulse API

P1-T02 implements a minimal FastAPI service with typed configuration, health/readiness routes and offline tests. P1-T06 adds opt-in authenticated database/Redis readiness. P2-T01/P2-T02 add provider contracts and offline configuration/approval/budget gates; concrete providers, workers, models, trading and application authentication remain unimplemented. Run locally on loopback; production readiness is a later phase.

## Toolchain and reproducible setup

The backend pins **CPython 3.13.18** in [.python-version](.python-version), uses **uv 0.14.0**, and records dependencies/hashes in [uv.lock](uv.lock). [pyproject.toml](pyproject.toml) defines the compatible ranges and development tools. The root Python selector remains the reviewed 3.13 release line; this backend pin is exact. See [foundation decisions](../docs/architecture/FOUNDATION.md) for provenance and Windows limitations.

From the repository root in PowerShell, the existing workspace uses these isolated paths:

```powershell
# First-time setup only; requires package/interpreter download access.
python -m venv tmp/tooling
tmp/tooling/Scripts/python.exe -m pip install --disable-pip-version-check uv==0.14.0
$env:UV_PYTHON_INSTALL_DIR = Join-Path (Get-Location) 'tmp/python'
$env:UV_CACHE_DIR = Join-Path (Get-Location) '.cache/uv'
tmp/tooling/Scripts/uv.exe python install 3.13.18 --no-bin
tmp/tooling/Scripts/uv.exe sync --project backend --locked
```

The bootstrap Python only installs uv into tmp/tooling; backend execution uses its own CPython 3.13.18 environment. Tooling, managed interpreters, caches and backend/.venv are ignored. No global Python replacement is needed. uv's optional Windows registry registration may be denied; explicit managed-interpreter discovery worked without it. Do not repeat setup if the existing environment is intact. On another supported system with uv installed, use uv sync --project backend --locked; provision the pinned interpreter through uv as needed.

Do not share .venv between Windows and WSL. Future Celery workers run on Linux. Dependency changes require an intentional uv lock update and relevant validation; a routine sync must use --locked. An offline sync succeeds only after the required packages/interpreter have been cached.

P2-T04 adds optional offline-tested OpenAI analysis and Groww CASH quote adapters, with explicit
capability-scoped approval and direct-call budget gates. No live bindings are composed by default.
See [paid design/recovery](../docs/architecture/PAID_ADAPTERS.md) and dated
[provider policy](../docs/architecture/PROVIDER_POLICY.md). No dependency change; production
paid activation still requires durable shared enforcement, crash recovery and billing reconciliation.

## Start and stop

From the repository root:

```powershell
backend/.venv/Scripts/python.exe -m uvicorn marketpulse_api.main:create_app --factory --host 127.0.0.1 --port 8000
```

Stop with Ctrl+C. On Linux, use backend/.venv/bin/python in place of the Windows interpreter path. With uv on PATH, uv run --project backend --locked python -m uvicorn marketpulse_api.main:create_app --factory --host 127.0.0.1 --port 8000 is an alternative. No provider, database, model or network client starts automatically. Settings load during ASGI lifespan startup, not module import. Never disable lifespan processing.

| Route | Contract |
| --- | --- |
| GET /health | 200 with status ok and service marketpulse-api; liveness does not depend on external services. |
| GET /ready | 200 after successful startup when all explicitly required checks succeed; otherwise 503. Response includes scope and dependency statuses, never DSNs/credentials/exception text. |
| /docs and /openapi.json | FastAPI's local API schema; no configuration values are exposed. |

Default readiness is **service_only**, with no external checks. It does not certify PostgreSQL, Redis, models or providers. READINESS_REQUIRED_DEPENDENCIES can name database and/or redis. P1-T06 ships opt-in authenticated database/Redis readiness adapters; see the local development runbook. A dependency without an injected or built-in check returns 503/check_not_registered. Future adapters can supply async checks through create_app's readiness_checks argument; they run only when required, have bounded timeouts, and are reevaluated each request so outage/recovery is visible. Their safe result reasons are check_not_registered, check_failed and check_timed_out. The two supported checks run sequentially, so the worst-case duration is at most twice the configured per-check timeout for cooperative async checks.

## Configuration

By default only process environment is read. There is no implicit .env search. To load an explicit local dotenv file, set MARKETPULSE_ENV_FILE to its path before startup; process environment overrides file values. Copy [.env.example](../.env.example) to an ignored .env if needed, then change values locally. A missing selected file or invalid typed setting stops startup with a redacted error.

| Settings | Accepted values / defaults |
| --- | --- |
| APP_ENV | development (default), test, production; this does not enable production security controls. |
| LOG_LEVEL | INFO default; DEBUG/WARNING/ERROR/CRITICAL also accepted. This setting is validated; Uvicorn logging is controlled by its --log-level option. |
| MARKET_DATA_PROVIDER / NEWS_PROVIDER | free (default) or groww / gdelt_rss; concrete provider adapters are not implemented. |
| LLM_PROVIDER / EMBEDDING_PROVIDER | ollama (default) or openai; no model/client is loaded. |
| PAID_PROVIDERS_ENABLED / PAID_API_CALLS_APPROVED | false by default; both true require a paid selector, positive cap and credential. Dispatch additionally requires an injected run approval. |
| PAID_API_BUDGET_INR | Zero by default; positive finite INR for explicit paid configuration, at most 999999999999 and six fractional places. |
| TRADING_MODE / LIVE_TRADING_ENABLED | paper / false only. There is no live execution implementation. |
| READINESS_REQUIRED_DEPENDENCIES | JSON array, default []; unique values database and/or redis. |
| READINESS_TIMEOUT_SECONDS | Finite number greater than zero and at most 10; default 0.5 seconds per check. |
| DATABASE_URL / REDIS_URL | Optional redacted opaque strings; no connection or URL validation occurs until adapters are implemented. |
| OPENAI_API_KEY, GROWW_API_KEY, GROWW_API_SECRET, GROWW_ACCESS_TOKEN, FREE_MARKET_DATA_API_KEY, AUTH_SECRET | Optional redacted secrets; selected paid providers require a nonblank OpenAI key or Groww access token. Credentials alone cannot activate services. |

Other fields in the shared example are reserved for later services and ignored by this skeleton. Do not serialize raw secret values or log Pydantic validation inputs. Public startup uses load_settings, which suppresses input-bearing exception context. No credentials or private data belong in fixtures.

## Validation

Run from repository root after locked setup:

```powershell
backend/.venv/Scripts/python.exe -m pytest -W error backend/tests/test_health.py backend/tests/test_settings.py
backend/.venv/Scripts/ruff.exe check backend
backend/.venv/Scripts/ruff.exe format --check backend
backend/.venv/Scripts/python.exe -m mypy --config-file backend/pyproject.toml backend/src
python scripts/validate_workflow.py
python scripts/validate_foundation.py
```

From backend/, .venv/Scripts/python.exe -m mypy src is equivalent. Tests use Starlette's supported httpx2 client and block external DNS/TCP connections; Windows asyncio loopback socket pairs are permitted. Tests cover service lifecycle, missing/failed/timed-out checks and recovery, free defaults, invalid input, explicit dotenv precedence and secret redaction. No live provider is called.

The P1-T02 session also verified real Uvicorn startup on ephemeral loopback ports for healthy, missing-check and invalid-configuration scenarios, and stopped every child process. This is local skeleton evidence, not a production security/infrastructure audit. Foundation validation must use default mode now; --scaffold-only intentionally rejects the implemented backend.

## Next boundaries

Follow [Phase 01](../docs/development/phases/PHASE_01.md) and [handover](../docs/development/HANDOVER.md). P1-T03 now supplies the frontend shell and server-mediated connectivity check; P1-T04/P1-T06 supply validated infrastructure and readiness. P2-T02 is completed; P2-T03 requires separate authorization. Preserve this service and its lockfile. No automatic commit, push or next-task execution.

See [provider configuration and budget design](../docs/architecture/PROVIDER_CONFIGURATION.md) for trusted composition, exact reservations, expiry, redaction and process-local limitations. No concrete paid integration is enabled.

P2-T03 adds offline-tested free adapters and optional metadata fields. No startup hook or route activates them. See [composition and troubleshooting](../docs/architecture/FREE_ADAPTERS.md) and [permissions](../docs/architecture/PROVIDER_POLICY.md). httpx2 is now a runtime dependency at its existing locked version. Run backend/.venv/Scripts/python.exe -m pytest -W error backend/tests/providers/test_free_adapters.py for acceptance.
