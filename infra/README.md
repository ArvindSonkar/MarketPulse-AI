# Infrastructure boundary

Status: scaffold only; no Compose manifest, image, volume or running service was created. Local stack implementation belongs to **P1-T04**.

The planned local stack provides PostgreSQL with pgvector, Redis, MLflow and later Linux workers. Services bind to loopback by default, use health checks and separate disposable test storage from durable development data. Volumes, database dumps and model artifacts stay outside Git. Redis must not be the sole durable source of truth.

Use Linux containers and the Docker Compose plugin (docker compose). Windows development uses WSL2 with a supported Ubuntu environment and Docker Engine/Compose there; no paid Docker subscription is required by the design. Docker Desktop is optional only if the user already has an appropriate license; never purchase it or assume universal free eligibility. Validate the selected environment before implementing containers. The presence of wsl.exe alone does not establish that WSL2 or a distribution is usable.

PostgreSQL/pgvector, Redis, MLflow and container image versions will be selected and pinned together during P1-T04 after checking compatibility, licenses and current security updates. Do not use floating latest tags in the eventual reproducible stack. No images are downloaded by this scaffold.

See [foundation decisions](../docs/architecture/FOUNDATION.md), [master plan](../docs/development/MASTER_PLAN.md) and [Phase 01](../docs/development/phases/PHASE_01.md). No infrastructure start command exists yet.
