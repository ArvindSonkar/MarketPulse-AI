# Local infrastructure — P1-T04

P1-T04 is COMPLETED using Rancher Desktop with dockerd/Moby. Configuration, startup, health/authentication, Windows/Rancher-WSL networking and isolated restart/recreation persistence PASS. The three development containers remain healthy; disposable test resources were removed.

## Runtime prerequisites and verified environment

Use local Linux Docker Engine 28+ and a current Compose plugin (2.24+ or compatible newer major) plus Python 3.10+ for the standard-library scripts. The checker refuses remote Docker endpoints. Current verified environment: Rancher Desktop WSL Distribution, Engine 29.9.2 linux/amd64, Windows Rancher CLI 29.9.3-rd, Compose v5.7.0 and default context. These are observed versions, not an instruction to replace the user's other CLI installations.

The prior blocker was resolved by the user installing Rancher Desktop/Moby. No Docker Desktop subscription, system installation, socket permission change or Rancher daemon/firewall change was made by this task. The agent sandbox cannot access the Docker named pipe/configuration; normal approved Windows permissions work. Do not make the socket world-writable or switch to a remote daemon.

Rancher's own WSL distribution has a working Docker socket and verified service access. The separate Ubuntu WSL distribution still lacks Docker integration; it is not required for the validated Windows CLI workflow. To use native Ubuntu commands later, enable its integration through Rancher Desktop with normal permissions, then verify that it reaches the same daemon. Do not use a stale Docker Desktop symlink or share Windows application environments with Linux.

Engine 28+ includes the localhost publication isolation fix described in [Docker port publishing](https://docs.docker.com/engine/network/port-publishing/). See [Docker Compose networking](https://docs.docker.com/compose/how-tos/networking/) for the distinction between internal networks and host port publication.

## Services and storage

| Service | Pinned version | Host endpoint | Durable named volume |
| --- | --- | --- | --- |
| PostgreSQL + pgvector | PostgreSQL 18.7; pgvector 1.0.0; Trixie | 127.0.0.1:5432 | marketpulse-local_postgres_data |
| Redis | 8.12.2; Trixie | 127.0.0.1:6379 | marketpulse-local_redis_data |
| MLflow tracking | 3.18.2 | http://127.0.0.1:5000 | marketpulse-local_mlflow_data |

[compose.yaml](compose.yaml) pins image index SHA256 digests. It uses JSON syntax, a valid YAML subset, so Python reads the same manifest without installing a parser. Compose remains the authoritative schema/runtime validator. [Image provenance](IMAGES.md) records registry metadata and license references. No floating latest tags, container builds or startup package installs are used.

PostgreSQL 18 mounts `/var/lib/postgresql`, not the pre-18 data path. A fresh cluster runs [init.sql](postgres/init.sql) to enable `vector` in database `marketpulse`; no domain schema exists. Its health check authenticates over TCP and verifies the extension version. The local bootstrap user `marketpulse` is an administrator, not a production application role. Existing volumes do not rerun initialization: never delete them to repair a failed extension check; diagnose and apply a reviewed migration.

Redis uses a generated ACL, authenticated PING, AOF (`appendfsync everysec`), snapshots and a 256 MiB no-eviction limit. Graceful restart/recreation should preserve data; abrupt power loss can lose approximately the latest second of AOF writes. Redis is never the sole durable source of truth.

MLflow uses SQLite metadata and local artifacts together in `/mlflow-data`, avoiding extra drivers or research database coupling. This provisions tracking only: no model, training, inference, provider, gateway or ingestion. Telemetry is off; Host/CORS allowlists and frame restrictions remain enabled. The image uses its default user, a read-only root filesystem, all capabilities dropped and temporary `/tmp`; production user isolation/authentication is not claimed.

## Setup and startup

Run from repository root in Windows PowerShell with Rancher Desktop running in dockerd/Moby mode. If this terminal predates installation and cannot find docker, select the existing CLI for this process only:

```powershell
$env:PATH = 'C:/Users/arso0922/AppData/Local/Programs/Rancher Desktop/resources/resources/win32/bin;' + $env:PATH
docker version
docker compose version
docker context show
python scripts/init_local_stack.py
docker compose -f infra/compose.yaml config --quiet
docker compose -f infra/compose.yaml up -d
docker compose -f infra/compose.yaml up -d --wait --wait-timeout 180
python scripts/check_local_stack.py
```

Use the actual installed Rancher path on other machines; do not change global PATH or Docker context automatically. The optional native WSL/Linux workflow uses the same commands with python3 from repository root, but requires working integration and local Unix-socket access. Never share Windows .venv/node_modules with Linux. First start pulls the pinned public images; no provider or paid registry subscription is configured.

Setup generates random credentials and a matching Redis ACL under ignored `infra/secrets/`. It never prints values, replaces existing files or silently repairs partial credentials. Linux creates a private directory with container-readable files; Windows/DrvFS relies on inherited Windows ACLs, so keep this checkout accessible only to intended local users. Compose file secrets are local bind mounts, not an encrypted vault. Keep credentials out of environment examples, URLs, shell history and Git. Preserve the PostgreSQL password with its volume; regenerating a file does not rotate an initialized database password.

Ports publish only on IPv4 loopback, on a standard project bridge whose default publication address is also 127.0.0.1. The original internal-only bridge prevented actual host publication and was corrected during live acceptance. This bridge permits outbound connectivity; it is not an egress firewall. No provider credentials/workloads are configured and MLflow telemetry remains disabled. Do not attach untrusted workloads. No Docker socket or host network is used. Services do not restart automatically on login. MLflow has no login in this stack: use a trusted single-user machine, not public/shared deployment. Verify Windows-to-WSL localhost forwarding; do not widen bindings as a workaround. No application environment file or provider credential is loaded.

## Acceptance and regression checks

```powershell
python scripts/check_local_stack.py --static
python -m unittest discover -s scripts/tests -p test_local_stack.py -v
docker compose -f infra/compose.yaml config --quiet
docker compose -f infra/compose.yaml up -d
docker compose -f infra/compose.yaml up -d --wait --wait-timeout 180
python scripts/check_local_stack.py
python scripts/check_local_stack.py --persistence
python scripts/validate_workflow.py
python scripts/validate_foundation.py
```

Default checks read project health, image references, runtime versions, requested and actual published port bindings, and network policy. They exercise PostgreSQL SQL/pgvector and invalid-password rejection, Redis authentication/rejection, MLflow APIs, and host loopback PostgreSQL SCRAM challenge, Redis AUTH/PING, MLflow UI/version/health and rejection of an untrusted Host header. They do not restart or write development data. Missing tools/daemon/containers/extensions, wrong versions or failed probes exit nonzero. Raw command output is withheld to protect secrets; inspect local logs for details. MLflow acceptance HTTP requests have a 15-second deadline and outer Docker execution is bounded to 30 seconds; there are no automatic retries.

`--persistence` starts a unique `marketpulse-check-<uuid>` project on an internal network without host ports and with separate named volumes. It writes synthetic SQL, Redis, MLflow experiment metadata and one tiny text artifact, verifies survival after graceful restart and container recreation, then removes only that project's containers/network/volumes in `finally`. It refuses pre-existing project resources. Development volumes are never selected for cleanup. If cleanup fails, the unique project name is printed for manual inspection.

Offline tests cover unsafe policy changes, credential preservation, partial-file refusal, unavailable/remote Docker, redacted failures/timeouts, missing containers and project-collision safety. They do not establish that images run. Backend and frontend unit suites are relevant regressions; preserve both application lockfiles/environments.

## Resources and shutdown

Configured ceilings: PostgreSQL 1 GiB/1 CPU, Redis 512 MiB/0.5 CPU, MLflow 1 GiB/1 CPU; aggregate 2.5 GiB/2.5 CPU. Allow 4 GiB RAM and 2–4 logical CPUs for one stack, or 8 GiB for development plus isolated tests, plus OS/application overhead. Reserve approximately 10 GiB free disk initially for unpacked images and disposable storage; this is an estimate, not a measured footprint. Database/artifact growth has no disk quota. Logs rotate at 3 × 10 MiB per service. No GPU is needed. WSL reported approximately 15.5 GiB RAM; virtual filesystem free space does not prove physical Windows disk capacity.

```sh
# Stop, preserving containers and volumes:
docker compose -f infra/compose.yaml stop
# Start existing containers:
docker compose -f infra/compose.yaml start
# Remove containers/network, preserving development volumes:
docker compose -f infra/compose.yaml down
# Inspect health and local logs:
docker compose -f infra/compose.yaml ps
docker compose -f infra/compose.yaml logs --tail 100
```

Never use `down --volumes`, volume prune or system prune on development storage. Backups/restoration, production authentication/TLS, application database/Redis adapters and CI remain later work. FastAPI still reports service-only readiness; this stack does not integrate it with the application. P1-T04 is complete; P1-T05 requires separate authorization.
