# Backend boundary

Status: scaffold only; no application, dependency manifest, database schema or worker exists. FastAPI initialization belongs to **P1-T02**.

The planned Python/FastAPI service owns typed API schemas, validated settings, provider selection and durable data access. Celery workers will reuse backend domain logic for ingestion, enrichment, prediction, outcome evaluation and supervised retraining. PostgreSQL/pgvector is durable storage; Redis is transient transport/cache. MLflow records model lineage and approved promotion/rollback. Providers remain free/local by default and cannot silently fall back to paid services. No live-order interface is permitted.

Use standard, GIL-enabled **CPython 3.13.x** and **uv**, selected by [.python-version](../.python-version) and [toolchain.json](../toolchain.json). At P1-T02, select a current patched interpreter and stable uv release, record exact versions, create pyproject.toml with requires-python >=3.13,<3.14, and commit uv.lock. Use a backend-local .venv; later reproducible setup uses uv sync --locked and tests use uv run --locked python -m pytest (or the explicit environment interpreter). These are future commands, not working setup steps today.

Native Windows may run FastAPI and offline unit tests once dependencies are validated. Celery workers and service integration run on Linux, including WSL2/Linux containers on Windows. Never share a .venv across Windows and WSL. uv-managed interpreters use Astral's python-build-standalone distributions; approve tool provisioning normally and record the actual interpreter source/version. No runtime was downloaded in P1-T01.

See [foundation decisions](../docs/architecture/FOUNDATION.md), [master plan](../docs/development/MASTER_PLAN.md) and [Phase 01](../docs/development/phases/PHASE_01.md). Implementation dependencies are added only when required by their bounded task.
