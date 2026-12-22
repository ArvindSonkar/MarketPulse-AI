# P1-T04 image provenance

Resolved 2026-12-21 from public registry metadata; the same immutable image indexes were pulled and validated on Rancher Desktop Linux/amd64 during P1-T04 completion on 2026-12-22. Exact runtime versions and restart/recreation persistence passed.

| Image tag | Immutable index SHA256 |
| --- | --- |
| pgvector/pgvector:1.0.0-pg18-trixie | 63e9cea029fb69c2afb405eadc3e39e40d0619028d7745d203c04fd3352d3f2d |
| redis:8.12.2-trixie | f0f308ce3b9a22a57e11df9e8d7fdfc48daf4351c3ca3d2c017a2fb0e9df071a |
| ghcr.io/mlflow/mlflow:v3.18.2 | fd627a926b12cc242fa12617b5709dfe3b272a842b85ede1d7117a3edd4ee5e7 |

Docker Hub [pgvector metadata](https://hub.docker.com/v2/repositories/pgvector/pgvector/tags/1.0.0-pg18-trixie) and [Redis metadata](https://hub.docker.com/v2/repositories/library/redis/tags/8.12.2-trixie) supplied the first two digests. Public GHCR manifest `https://ghcr.io/v2/mlflow/mlflow/manifests/v3.18.2` supplied the third using an anonymous pull token; no user credentials were used/stored. Linux amd64 and arm64 manifests exist; amd64 was exercised here, arm64 remains unverified.

PostgreSQL amd64 config reports `PG_VERSION=18.7-1.pgdg13+5`, `PG_MAJOR=18`, `PGDATA=/var/lib/postgresql/18/docker`; Redis config reports `REDIS_VERSION=8.12.2`. pgvector 1.0.0 supports PostgreSQL 15+ in its [README](https://github.com/pgvector/pgvector/blob/v1.0.0/README.md). PostgreSQL 18 is supported per the [version policy](https://www.postgresql.org/support/versioning/). This metadata does not replace runtime tests.

Reviewed sources:

- [pgvector changelog](https://github.com/pgvector/pgvector/blob/v1.0.0/CHANGELOG.md) and [PostgreSQL-style license](https://github.com/pgvector/pgvector/blob/v1.0.0/LICENSE).
- [Redis 8.12.2 security release](https://github.com/redis/redis/releases/tag/8.12.2) and [license choices](https://redis.io/legal/licenses/): Redis 8 offers AGPLv3/RSALv2/SSPLv1; this local open-source deployment selects AGPLv3. Hosted/redistributed deployment needs a separate review.
- [MLflow 3.18.2 release](https://github.com/mlflow/mlflow/releases/tag/v3.18.2), [Apache-2.0 license](https://github.com/mlflow/mlflow/blob/v3.18.2/LICENSE.txt), [official image](https://mlflow.org/docs/latest/docker/), [SQLite backend](https://mlflow.org/docs/latest/tracking/backend-stores/), [network protection](https://mlflow.org/docs/latest/self-hosting/security/network/) and [telemetry opt-out](https://mlflow.org/docs/latest/community/usage-tracking/).

Updates must re-resolve digests, review current release/security/license notes, update manifest/checker versions together and rerun live/persistence checks. Pinning provides reproducibility, not a vulnerability scan. No production hardening or image security scan is claimed.
