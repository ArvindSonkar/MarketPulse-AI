# Foundation decisions

Decision ID: P1-T01. Reviewed: 2026-12-18. Original scope: repository layout/toolchain policy. P1-T02 now implements only the minimal backend and its isolated dependency environment; its resolved versions/evidence are recorded below. P1-T04 now adds the validated local container stack; no provider or executable CI workflow exists.

## Runtime and package-manager decisions

| Component | Selected version or policy | Declaration | Rationale and boundary |
| --- | --- | --- | --- |
| Frontend runtime | Node.js 24.x LTS | [.nvmrc](../../.nvmrc) | Supported LTS line with ecosystem maturity; recheck patches before P1-T03. |
| Frontend packages | npm 11.x; package-lock.json | [toolchain.json](../../toolchain.json) | One frontend package manager; record exact npm version and use npm ci after initialization. |
| Backend runtime | Standard CPython 3.13.x, not free-threaded | [.python-version](../../.python-version) | Security-maintained release line with published FastAPI and scikit-learn support; avoids using the detected Python 3.10 as the application runtime. |
| Backend packages | uv; pyproject.toml plus uv.lock | [toolchain.json](../../toolchain.json) | Resolve one reproducible dependency graph and isolated .venv; select and record an exact stable uv version in P1-T02. |
| Frontend libraries | Next.js App Router, React, TypeScript | P1-T03 package.json/package-lock.json | Select currently supported mutually compatible package versions when initializing; Next.js minimum Node requirement is satisfied by the selected line. |
| Service execution | Linux workers; WSL2/Linux containers on Windows | [toolchain.json](../../toolchain.json) | Celery does not support native Windows. FastAPI/offline tests may run natively once verified. |
| Database/queue/model services | PostgreSQL/pgvector, Redis, MLflow; Docker Compose plugin | P1-T04 manifest and runtime acceptance verified | Select compatible versions and immutable image references together during infrastructure work. |

These are **version-line selectors, not exact patch locks**. toolchain.json is the canonical decision record and the validator checks agreement with .nvmrc and .python-version. No tool automatically installs or upgrades a runtime from this file. Before initializing each application, resolve the current security-patched version within its selected line, record exact interpreter/runtime/package-manager versions and distribution provenance, pin CI/container versions, and commit the appropriate dependency lock. An unsupported/missing patch or incompatible dependency blocks that implementation task rather than causing a silent fallback. A line change requires updating this record, selectors and validation expectations together.

The evidence establishes a reasonable toolchain choice, not full-stack execution compatibility. Full package resolution, binary-wheel availability, native library behavior and integration tests remain acceptance requirements of the implementing tasks. Do not pre-install ML dependencies in the minimal backend task.

### P1-T02 resolved backend toolchain

Standard CPython **3.13.18**, uv **0.14.0** and uv_build **0.14.0** were provisioned and exercised on Windows x86-64. The exact backend interpreter is pinned in [backend/.python-version](../../backend/.python-version); root selectors retain their reviewed release lines. uv was installed from PyPI into ignored tmp/tooling using the existing Python 3.10, and uv's python-build-standalone distribution was installed into ignored tmp/python. The application uses backend/.venv; global Python was not replaced. Optional registry registration was denied, but explicit interpreter discovery and execution succeeded.

[backend/pyproject.toml](../../backend/pyproject.toml) and [backend/uv.lock](../../backend/uv.lock) define/lock the implemented service. Resolved direct runtime versions: FastAPI 0.168.3, Pydantic 2.14.4, pydantic-settings 2.16.4, Uvicorn 0.58.0. Development versions: httpx2 2.18.1, pytest 9.2.0, Ruff 0.17.8, mypy 1.20.2. Starlette 1.10.0 deprecated its httpx fallback, so the test client uses httpx2. No ML/data-provider dependencies were installed. Exact transitive artifacts/hashes are in uv.lock; use locked sync and deliberately update the lock when changing dependencies.

Evidence: locked offline sync/check; 33 offline tests with warnings as errors; lint/format and strict source type checks; three real loopback Uvicorn scenarios (healthy, missing required check, redacted invalid startup). This does not establish Linux, database, Redis, provider or production readiness. [Backend setup and contracts](../../backend/README.md) give exact commands. Settings are loaded at lifespan startup, with no network on import; default readiness certifies service_only, not future dependencies.

Implementation references reviewed: [FastAPI testing](https://fastapi.tiangolo.com/tutorial/testing/), [Pydantic settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/), [uv managed Python](https://docs.astral.sh/uv/guides/install-python/). Installed Starlette testclient source supplied the concrete httpx2 compatibility requirement when its public documentation endpoint was unavailable.

### P1-T03 resolved frontend toolchain

Node **24.24.0** and bundled npm **11.21.3** were recovered and exercised from ignored tmp/node/node-v24.24.0-win-x64. The original session downloaded the official Windows x64 archive and verified SHA256 97cde0e6f2bfc44422cdb37ea507ca06f257b8bd70852ee532d44684e46561fc against nodejs.org SHASUMS256.txt. Global Node 20 remains unchanged. [frontend/.node-version](../../frontend/.node-version) pins the exact runtime; root .nvmrc still selects 24.

Resolved direct libraries: Next.js 16.5.3, React/React DOM 19.3.1, TypeScript 6.0.3, ESLint 10.17.0, eslint-config-next 16.5.3, Vitest 5.1.2, Playwright 1.66.1, server-only 0.0.1. Exact type packages/transitives are in [package-lock.json](../../frontend/package-lock.json). TypeScript was selected within eslint-config-next's declared <6.1 range. Initial ESLint 9 was EOL and was replaced with supported ESLint 10; npm warns about older peer ranges on three transitive plugins, as Next.js documents. Do not bypass resolution with force/legacy-peer-deps. The final lint/types/build and lock dry run pass.

Architecture: static App Router shell plus dynamic same-origin status route; only the server-only entry reads BACKEND_API_BASE_URL. Fixed health/readiness paths, redacted schema reconstruction, three-second upstream/five-second browser deadlines, 16 KiB body caps, no redirects or credentials, no-store responses. Default service-only readiness does not imply data/model availability. No backend CORS changes, provider calls, authentication or infrastructure implementation were introduced. See [frontend runbook](../../frontend/README.md) and session log for evidence and remaining limits.

Sources reviewed during initialization/recovery: [Next.js installation](https://nextjs.org/docs/app/getting-started/installation), [Next.js ESLint compatibility](https://nextjs.org/docs/app/api-reference/config/eslint), [ESLint version support](https://eslint.org/version-support/), [official Node releases](https://nodejs.org/dist/index.json) and public npm registry package/peer metadata. Existing Edge exercised desktop/mobile layouts; Linux and other browsers remain unverified.

### P1-T04 validated infrastructure (2026-12-22)

PostgreSQL 18.7/pgvector 1.0.0, Redis 8.12.2 and MLflow 3.18.2 are pinned by immutable image index digest in [compose.yaml](../../infra/compose.yaml). [Image provenance](../../infra/IMAGES.md) records exact digests and upstream sources. PostgreSQL 18 data mounts /var/lib/postgresql; MLflow uses local SQLite/artifacts without provider/model workloads. JSON-form YAML supports standard-library policy checks; actual Compose and runtime acceptance passed.

User-provisioned Rancher Desktop dockerd/Moby was verified with Windows CLI 29.9.3-rd, Linux Engine 29.9.2/amd64, Compose v5.7.0 and default context. The sandbox cannot access Docker's named pipe; normal approved Windows execution works. Rancher WSL and Windows localhost networking pass; separate Ubuntu integration remains unavailable and optional. No Docker Desktop subscription, daemon/firewall or socket permission change was required.

The development project bridge uses explicit and default 127.0.0.1 publication. An initial internal-only network prevented host mappings; checker now verifies actual bindings and host protocols. This bridge permits outbound connectivity; telemetry is off and no paid credentials/workloads are configured. Disposable persistence tests remain internal/portless with separate named volumes. Local file secrets, authenticated PostgreSQL/Redis and bounded resources/logs are retained. See [runbook](../../infra/README.md) for limits and commands.

PASS: Compose config/up/wait, service health/authentication/pgvector, Windows/Rancher-WSL networking, isolated SQL/Redis/MLflow metadata/artifact persistence after restart and recreation, and cleanup. Fifteen offline tests and relevant application regressions pass. MLflow test request timeout is bounded to 15 seconds after a five-second post-restart timeout; no retries or relaxed data assertions. P1-T04 is COMPLETED; production authentication/TLS/backups, ARM, native Ubuntu integration, application adapters and CI remain unverified/later work.

## Compatibility evidence

The following primary sources were read on 2026-12-18; they can change and must be rechecked when provisioning:

- Node.js lists 24 as LTS and recommends LTS lines for production. [Node release policy](https://nodejs.org/en/about/previous-releases), [release schedule](https://github.com/nodejs/Release).
- Next.js lists Node.js 20.9 as its minimum and supports Windows/WSL and Linux; Node 24 meets that floor. [Next.js installation](https://nextjs.org/docs/app/getting-started/installation).
- CPython 3.13 is in security maintenance through October 2029. Security-phase releases are source-only, so a current patched Windows interpreter needs a suitable distributor rather than assuming a fresh python.org installer. [Python version status](https://devguide.python.org/versions/).
- FastAPI's maintained package metadata lists Python 3.13; scikit-learn lists 3.13 and publishes CPython 3.13 wheels for Windows and Linux. This does not replace dependency resolution tests. [FastAPI metadata](https://pypi.org/project/fastapi/), [scikit-learn metadata](https://pypi.org/project/scikit-learn/).
- uv supports version selection and uses Astral python-build-standalone for managed interpreters; the project workflow records dependencies in uv.lock. [uv Python versions](https://docs.astral.sh/uv/concepts/python-versions/), [uv projects](https://docs.astral.sh/uv/guides/projects/).
- Celery explicitly does not support Windows. Use Linux workers; do not rely on native Windows workaround pools as a production foundation. [Celery Windows FAQ](https://docs.celeryq.dev/en/stable/faq.html#does-celery-support-windows).
- Follow the official WSL setup and Docker Engine Ubuntu documentation when infrastructure provisioning is authorized. [Microsoft WSL installation](https://learn.microsoft.com/en-us/windows/wsl/install), [Docker Engine installation](https://docs.docker.com/engine/install/ubuntu/).

## Repository and service boundaries

| Path | Responsibility | First implementation task |
| --- | --- | --- |
| [frontend/](../../frontend/README.md) | Next.js/React/TypeScript user interface and typed API client; no browser secrets or direct database access | P1-T03 |
| [backend/](../../backend/README.md) | FastAPI, settings/domain schemas, provider boundaries; later Celery jobs and ML pipelines | P1-T02 |
| [infra/](../../infra/README.md) | Local Linux services, health/readiness, volumes and later release packaging | P1-T04 |
| [.github/workflows/](../../.github/workflows/README.md) | Offline CI; no automatic publishing or paid provider calls | P1-T05 |
| docs/architecture/ | Dated architecture/tool decisions and later operating runbooks | P1-T01 |
| [docs/development/](../development/DEVELOPMENT_STATE.md) | Task contracts, evidence, checkpoints and recovery | P0-T01 |
| [scripts/](../../scripts/validate_foundation.py) | Dependency-free repository checks, later bounded operating tools | P0-T01/P1-T01 |

FastAPI owns backend contracts and durable writes. PostgreSQL/pgvector stores versioned data/provenance; Redis handles transient queues/cache; Celery reuses backend services for idempotent jobs; MLflow records experiment/model lineage and controlled promotion. The frontend displays research state through backend APIs. Model inference, training, provider adapters, schemas and order simulation are all later work.

Keep all paid providers disabled and a zero budget in .env.example. Credentials alone never authorize a request. Free/local failure must not select paid fallback. Groww remains a future approved data-only adapter. Omit live order execution entirely; a flag must never unlock real-money trading.

## Windows setup and provisioning sequence

This sequence records the provisioning policy; P1-T02 completed the backend portion described above. P1-T03 completed isolated frontend provisioning and P1-T04 verified the local Rancher Desktop stack:

1. Keep the existing Windows checkout and all uncommitted work. Check Get-Command and --version for tools; use UTF-8 when reading Markdown with Windows PowerShell. Do not change global Git ownership exceptions.
2. For P1-T02, provision a supported stable uv and a current CPython 3.13 patch through the normal permission mechanism. Verify uv --version and the exact interpreter path/version; record provenance. Use a backend-local .venv and uv.lock. Documentation validators also run on the existing Python 3.10 because they use only its standard library; that does not qualify it for application development.
3. For P1-T03, select a current Node 24 patch and npm 11. On PowerShell use npm.cmd. .nvmrc supports compatible version managers; nvm-windows may require explicit version selection. Confirm the actual versions before creating package manifests; do not blindly install latest across major lines.
4. For P1-T04, verify Windows/virtualization support, WSL2 and a supported Linux distribution. Use Docker Engine plus Compose in Linux; the project does not require a paid Desktop subscription. Docker Desktop is optional only with an appropriate existing license. Check wsl --status, docker version and docker compose version in the intended environment when provisioning is authorized.
5. Keep Windows and WSL dependency environments separate: never share .venv or node_modules. If a Linux-side checkout is introduced later, first preserve/reconcile current uncommitted work; never move/delete this checkout automatically. Infrastructure images and volumes remain uncreated until their task.
6. Use loopback service bindings and disposable local test data. Future integration checks must explicitly select test storage; never run migrations or restores against private/production data.

## Observed local environment

| Tool | Observation in P1-T01 | Consequence |
| --- | --- | --- |
| Git | 2.39.0.windows.1; unborn main; no commits | No verified commit exists. Command-scoped safe.directory permits inspection. |
| Node | v20.20.2 | Does not match selected Node 24 line; provision before P1-T03. |
| npm | 10.8.2 outside sandbox; sandbox EPERM | Read-only escalated check succeeded. No ACL/global configuration changes; normal sandbox restriction remains. |
| Python | 3.10.6 | Runs documentation validators only; provision 3.13 before P1-T02. |
| uv | Not found on PATH | Provision during P1-T02; no installation in this task. |
| wsl.exe | Found on PATH | Distribution/version/readiness not checked; presence is not operational proof. |
| docker, psql, redis-server, ollama, gh, py | Not found on PATH | Installations outside PATH unknown; provision only when needed by the relevant task. |

The table records the historical P1-T01 inventory. P1-T02 added the isolated Python/uv/backend environment described above; global Node and Linux infrastructure remain unchanged; P1-T03 added the isolated Node/npm/frontend environment above. No full-stack integration, provider-license or production validation has occurred. No subscriptions, models or paid API calls were used. This implementation session did not commit or push.

## Validation and scope boundary

From the repository root, run with the available Python interpreter:

```powershell
python scripts/validate_foundation.py
python scripts/validate_workflow.py
```

The foundation validator checks required documents/paths, declaration types and agreement, supported chosen lines, Linux worker policy, safe flags, decision sections, links and whitespace. --scaffold-only additionally requires the frontend/backend/infra/workflows directories to contain only their placeholder README files. It does not inspect installed runtime versions, download anything or prove application compatibility. After later application initialization, use its default mode to check decisions without rejecting legitimate source files.

Backend tests/lint/type checks now exist; see backend/README.md. The original scaffold-only check is historical and should not be run against legitimate application source. Update [state](../development/DEVELOPMENT_STATE.md), [tracker](../development/TASK_TRACKER.md), [handover](../development/HANDOVER.md), [log](../development/SESSION_LOG.md) and the phase contract after validation, then stop. P1-T04 is completed with live/network/persistence evidence; P1-T05 is next only when separately authorized.
