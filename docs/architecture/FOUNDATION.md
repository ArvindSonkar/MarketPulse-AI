# Foundation decisions

Decision ID: P1-T01. Reviewed: 2026-12-18. Scope: repository layout and toolchain policy only. No application, provider, dependency environment, container or executable CI workflow is initialized by this decision.

## Runtime and package-manager decisions

| Component | Selected version or policy | Declaration | Rationale and boundary |
| --- | --- | --- | --- |
| Frontend runtime | Node.js 24.x LTS | [.nvmrc](../../.nvmrc) | Supported LTS line with ecosystem maturity; recheck patches before P1-T03. |
| Frontend packages | npm 11.x; package-lock.json | [toolchain.json](../../toolchain.json) | One frontend package manager; record exact npm version and use npm ci after initialization. |
| Backend runtime | Standard CPython 3.13.x, not free-threaded | [.python-version](../../.python-version) | Security-maintained release line with published FastAPI and scikit-learn support; avoids using the detected Python 3.10 as the application runtime. |
| Backend packages | uv; pyproject.toml plus uv.lock | [toolchain.json](../../toolchain.json) | Resolve one reproducible dependency graph and isolated .venv; select and record an exact stable uv version in P1-T02. |
| Frontend libraries | Next.js App Router, React, TypeScript | P1-T03 manifest/lock, not yet created | Select currently supported mutually compatible package versions when initializing; Next.js minimum Node requirement is satisfied by the selected line. |
| Service execution | Linux workers; WSL2/Linux containers on Windows | [toolchain.json](../../toolchain.json) | Celery does not support native Windows. FastAPI/offline tests may run natively once verified. |
| Database/queue/model services | PostgreSQL/pgvector, Redis, MLflow; Docker Compose plugin | P1-T04 manifest, not yet created | Select compatible versions and immutable image references together during infrastructure work. |

These are **version-line selectors, not exact patch locks**. toolchain.json is the canonical decision record and the validator checks agreement with .nvmrc and .python-version. No tool automatically installs or upgrades a runtime from this file. Before initializing each application, resolve the current security-patched version within its selected line, record exact interpreter/runtime/package-manager versions and distribution provenance, pin CI/container versions, and commit the appropriate dependency lock. An unsupported/missing patch or incompatible dependency blocks that implementation task rather than causing a silent fallback. A line change requires updating this record, selectors and validation expectations together.

The evidence establishes a reasonable toolchain choice, not full-stack execution compatibility. Full package resolution, binary-wheel availability, native library behavior and integration tests remain acceptance requirements of the implementing tasks. Do not pre-install ML dependencies in the minimal backend task.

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

This is a future setup sequence, not an installation performed by P1-T01:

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

There is no runtime, dependency, license or end-to-end integration validation beyond the specific source/inventory evidence above. No subscription, model download, dependency installation, paid API call, commit or push occurred.

## Validation and scope boundary

From the repository root, run with the available Python interpreter:

```powershell
python scripts/validate_foundation.py --scaffold-only
python scripts/validate_workflow.py
```

The foundation validator checks required documents/paths, declaration types and agreement, supported chosen lines, Linux worker policy, safe flags, decision sections, links and whitespace. --scaffold-only additionally requires the frontend/backend/infra/workflows directories to contain only their placeholder README files. It does not inspect installed runtime versions, download anything or prove application compatibility. After later application initialization, use its default mode to check decisions without rejecting legitimate source files.

No application lint/typecheck/build/test command exists yet. Those checks are not applicable to P1-T01. Update [state](../development/DEVELOPMENT_STATE.md), [tracker](../development/TASK_TRACKER.md), [handover](../development/HANDOVER.md), [log](../development/SESSION_LOG.md) and the phase contract after validation, then stop. P1-T02 is next in tracker order.
