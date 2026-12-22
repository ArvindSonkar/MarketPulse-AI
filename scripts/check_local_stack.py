"""P1-T04 checks. Default: running stack; --static: offline; --persistence: isolated test.

Uses only Python's standard library and Docker Compose, never provider/model APIs.
The disposable persistence test removes only resources with its unique project name.
"""

import argparse
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import uuid
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "infra" / "compose.yaml"
SERVICES = {"postgres", "redis", "mlflow"}
PORTS = {"postgres": 5432, "redis": 6379, "mlflow": 5000}
IMAGES = {
    "postgres": "pgvector/pgvector:1.0.0-pg18-trixie",
    "redis": "redis:8.12.2-trixie",
    "mlflow": "ghcr.io/mlflow/mlflow:v3.18.2",
}
LOCAL_NETWORK = {
    "driver": "bridge",
    "driver_opts": {"com.docker.network.bridge.host_binding_ipv4": "127.0.0.1"},
}


class StackError(Exception):
    """Safe diagnostic without subprocess output or credentials."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise StackError(message)


def validate_config(config: dict) -> None:
    require(
        config.get("name") == "marketpulse-local", "Unexpected development project name"
    )
    require(
        set(config.get("services", {})) == SERVICES,
        "Expected only postgres, redis and mlflow",
    )
    require(
        config.get("networks") == {"local": LOCAL_NETWORK},
        "Require project bridge with loopback-only default publication",
    )
    require(
        config.get("volumes")
        == {"postgres_data": {}, "redis_data": {}, "mlflow_data": {}},
        "Require project-owned durable volumes",
    )
    for name, service in config["services"].items():
        require(
            re.fullmatch(
                re.escape(IMAGES[name]) + r"@sha256:[0-9a-f]{64}",
                service.get("image", ""),
            )
            is not None,
            f"{name}: require approved version and immutable digest",
        )
        require(
            service.get("ports") == [f"127.0.0.1:{PORTS[name]}:{PORTS[name]}"],
            f"{name}: require fixed loopback port",
        )
        require(
            service.get("networks") == ["local"] and "network_mode" not in service,
            f"{name}: invalid network",
        )
        require(
            not service.get("privileged")
            and "devices" not in service
            and "build" not in service,
            f"{name}: unexpected host/build access",
        )
        require(
            "no-new-privileges:true" in service.get("security_opt", []),
            f"{name}: missing privilege restriction",
        )
        require(
            bool(service.get("mem_limit"))
            and service.get("pids_limit", 0) > 0
            and service.get("cpus", 0) > 0,
            f"{name}: missing resource limits",
        )
        health = service.get("healthcheck", {})
        require(
            bool(health.get("test"))
            and not health.get("disable")
            and health.get("timeout") == "5s",
            f"{name}: missing bounded health check",
        )
        target = {
            "postgres": "/var/lib/postgresql",
            "redis": "/data",
            "mlflow": "/mlflow-data",
        }[name]
        require(
            f"{name}_data:{target}" in service.get("volumes", []),
            f"{name}: wrong persistent mount",
        )
        require(
            len(service["volumes"]) == (1 if name == "mlflow" else 2),
            f"{name}: unexpected mount",
        )
        for volume in service.get("volumes", []):
            if isinstance(volume, dict):
                require(
                    volume.get("read_only") is True
                    and volume.get("bind", {}).get("create_host_path") is False,
                    f"{name}: unsafe bind mount",
                )
                require(
                    volume.get("source")
                    == {
                        "postgres": "./postgres/init.sql",
                        "redis": "./redis/redis.conf",
                    }.get(name),
                    f"{name}: unexpected bind source",
                )
    require(
        config["secrets"]
        == {
            n: {"file": f"./secrets/{n}"}
            for n in ("postgres_password", "redis_password", "redis_acl")
        },
        "Unexpected credential source",
    )
    pg = config["services"]["postgres"]
    require(
        pg["environment"].get("POSTGRES_PASSWORD_FILE")
        == "/run/secrets/postgres_password"
        and "POSTGRES_PASSWORD" not in pg["environment"],
        "Postgres must use a file secret",
    )
    require(
        pg["environment"].get("POSTGRES_INITDB_ARGS") == "--auth-host=scram-sha-256",
        "Postgres requires authenticated TCP",
    )
    mlflow = config["services"]["mlflow"]
    require(
        mlflow["environment"].get("MLFLOW_DISABLE_TELEMETRY") == "true"
        and mlflow["environment"].get("DO_NOT_TRACK") == "true",
        "MLflow telemetry must remain off",
    )
    for key in (
        "PAID_PROVIDERS_ENABLED",
        "PAID_API_CALLS_APPROVED",
        "LIVE_TRADING_ENABLED",
    ):
        require(
            mlflow["environment"].get(key) == "false",
            "Paid/live settings must remain off",
        )
    require(
        mlflow.get("read_only") is True and mlflow.get("cap_drop") == ["ALL"],
        "MLflow filesystem/capability restrictions missing",
    )
    require(
        "--disable-security-middleware" not in mlflow["command"]
        and "--allowed-hosts" in mlflow["command"],
        "MLflow host protection required",
    )


def run(command: list[str], *, input_text: str | None = None, timeout: int = 30) -> str:
    try:
        result = subprocess.run(
            command,
            input=input_text,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise StackError(
            "Docker command unavailable or timed out; check local Engine/Compose permissions"
        ) from exc
    require(
        result.returncode == 0,
        "Docker command failed; inspect local Engine/Compose setup and service logs (output withheld to protect secrets)",
    )
    return result.stdout.strip()


def active_bindings(container: dict) -> dict:
    """Ignore exposed-but-unpublished ports; inspect actual daemon publication."""
    return {
        port: bindings
        for port, bindings in (
            container.get("NetworkSettings", {}).get("Ports") or {}
        ).items()
        if bindings
    }


def host_network() -> None:
    """Exercise host-to-Linux-container loopback forwarding without extra clients."""

    def read_exact(connection: socket.socket, count: int) -> bytes:
        data = b""
        while len(data) < count:
            part = connection.recv(count - len(data))
            require(bool(part), "Host protocol response ended early")
            data += part
        return data

    with socket.create_connection(("127.0.0.1", 5432), timeout=5) as connection:
        startup = (
            struct.pack("!I", 196608)
            + b"user\x00marketpulse\x00database\x00marketpulse\x00\x00"
        )
        connection.sendall(struct.pack("!I", len(startup) + 4) + startup)
        kind = read_exact(connection, 1)
        length = struct.unpack("!I", read_exact(connection, 4))[0]
        require(8 <= length <= 16384, "Invalid PostgreSQL host response size")
        payload = read_exact(connection, length - 4)
        require(
            kind == b"R"
            and struct.unpack("!I", payload[:4])[0] == 10
            and b"SCRAM-SHA-256" in payload,
            "Host PostgreSQL must require SCRAM authentication",
        )
    with (
        socket.create_connection(("127.0.0.1", 6379), timeout=5) as connection,
        connection.makefile("rb") as response,
    ):
        connection.sendall(b"*1\r\n$4\r\nPING\r\n")
        require(
            response.readline(1024).startswith(b"-NOAUTH"),
            "Host Redis accepted unauthenticated access",
        )
        password = (ROOT / "infra" / "secrets" / "redis_password").read_bytes().strip()
        connection.sendall(
            b"*2\r\n$4\r\nAUTH\r\n$"
            + str(len(password)).encode()
            + b"\r\n"
            + password
            + b"\r\n"
        )
        require(
            response.readline(1024) == b"+OK\r\n",
            "Host Redis authentication failed",
        )
        connection.sendall(b"*1\r\n$4\r\nPING\r\n")
        require(response.readline(1024) == b"+PONG\r\n", "Host Redis PING failed")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for path in ("/health", "/version", "/"):
        with opener.open("http://127.0.0.1:5000" + path, timeout=10) as response:
            require(response.status == 200, "Host MLflow request failed")
            if path == "/version":
                require(
                    response.read(128).strip() == b"3.18.2",
                    "Unexpected host MLflow version",
                )
    request = urllib.request.Request(
        "http://127.0.0.1:5000/", headers={"Host": "untrusted.invalid"}
    )
    try:
        with opener.open(request, timeout=5):
            raise StackError("MLflow accepted an untrusted Host header")
    except urllib.error.HTTPError as exc:
        require(exc.code in (400, 403), "Unexpected MLflow Host rejection status")
    print(
        "PASS: host loopback PostgreSQL authentication challenge, Redis authentication and MLflow HTTP/Host protection.",
        flush=True,
    )


class Stack:
    def __init__(self, manifest: Path = MANIFEST, project: str = "marketpulse-local"):
        self.manifest = manifest
        self.project = project

    def compose(
        self, *args: str, input_text: str | None = None, timeout: int = 30
    ) -> str:
        return run(
            ["docker", "compose", "-f", str(self.manifest), "-p", self.project, *args],
            input_text=input_text,
            timeout=timeout,
        )

    def sql(self, query: str) -> str:
        return self.compose(
            "exec",
            "-T",
            "postgres",
            "sh",
            "-ec",
            'export PGPASSWORD="$(cat /run/secrets/postgres_password)"; exec psql -X -h 127.0.0.1 -U marketpulse -d marketpulse -v ON_ERROR_STOP=1 -Atq -f -',
            input_text=query,
        )

    def redis(self, *args: str) -> str:
        return self.compose(
            "exec",
            "-T",
            "redis",
            "sh",
            "-ec",
            'export REDISCLI_AUTH="$(cat /run/secrets/redis_password)"; exec redis-cli --no-auth-warning --raw "$@"',
            "sh",
            *args,
        )

    def http(
        self,
        path: str,
        method: str = "GET",
        data: bytes | None = None,
        content_type: str = "application/json",
    ) -> str:
        # Runs in the MLflow container: works identically for the portless test project.
        code = (
            "import urllib.request; req=urllib.request.Request("
            + repr("http://127.0.0.1:5000" + path)
            + ",data="
            + repr(data)
            + ",method="
            + repr(method)
            + ",headers={'Content-Type':"
            + repr(content_type)
            + "}); print(urllib.request.urlopen(req,timeout=15).read().decode())"
        )
        try:
            return self.compose("exec", "-T", "mlflow", "python", "-c", code)
        except StackError as exc:
            raise StackError(
                f"MLflow {method} {path.split('?')[0]} failed: {exc}"
            ) from exc

    def check(self, config: dict, *, published: bool = True) -> None:
        ids = self.compose("ps", "--all", "--quiet").splitlines()
        require(len(ids) == 3, "Expected exactly three project containers")
        containers = json.loads(run(["docker", "inspect", *ids]))
        seen = set()
        for container in containers:
            labels = container["Config"].get("Labels", {})
            name = labels.get("com.docker.compose.service")
            require(
                labels.get("com.docker.compose.project") == self.project
                and name in SERVICES
                and name not in seen,
                "Unexpected container ownership",
            )
            seen.add(name)
            require(
                container["State"].get("Running")
                and container["State"].get("Health", {}).get("Status") == "healthy",
                f"{name}: not healthy",
            )
            require(
                container["Config"]["Image"] == config["services"][name]["image"],
                f"{name}: running image differs from manifest",
            )
            bindings = container["HostConfig"].get("PortBindings") or {}
            expected = (
                {
                    f"{PORTS[name]}/tcp": [
                        {"HostIp": "127.0.0.1", "HostPort": str(PORTS[name])}
                    ]
                }
                if published
                else {}
            )
            require(bindings == expected, f"{name}: unexpected published ports")
            require(
                active_bindings(container) == expected,
                f"{name}: actual published ports differ from requested bindings",
            )
        networks = json.loads(
            run(["docker", "network", "inspect", self.project + "_local"])
        )
        require(
            len(networks) == 1 and networks[0].get("Internal") is (not published),
            "Running network isolation differs from the selected mode",
        )
        if published:
            require(
                networks[0]
                .get("Options", {})
                .get("com.docker.network.bridge.host_binding_ipv4")
                == "127.0.0.1",
                "Running bridge lacks loopback default publication",
            )
        require(
            self.sql("SELECT current_setting('server_version_num');") == "180007",
            "Unexpected PostgreSQL runtime version",
        )
        require(
            self.sql("SELECT extversion FROM pg_extension WHERE extname='vector';")
            == "1.0.0",
            "pgvector extension missing/wrong version",
        )
        require(
            self.sql("SELECT '[1,2,3]'::vector <-> '[1,2,3]'::vector;") == "0",
            "pgvector SQL probe failed",
        )
        self.compose(
            "exec",
            "-T",
            "postgres",
            "sh",
            "-ec",
            "if PGPASSWORD=p1t04-intentionally-invalid psql -X -w -h 127.0.0.1 -U marketpulse -d marketpulse -c 'SELECT 1' >/dev/null 2>&1; then exit 1; fi",
        )
        require(self.redis("PING") == "PONG", "Redis authenticated PING failed")
        require(
            "redis_version:8.12.2" in self.redis("INFO", "server"),
            "Unexpected Redis runtime version",
        )
        unauth = self.compose("exec", "-T", "redis", "redis-cli", "--raw", "PING")
        require("NOAUTH" in unauth, "Redis accepted an unauthenticated request")
        require(self.http("/health").lower() == "ok", "MLflow health failed")
        require(self.http("/version") == "3.18.2", "Unexpected MLflow runtime version")
        self.http("/api/2.0/mlflow/experiments/search", "POST", b'{"max_results":1}')
        if published:
            host_network()


def prerequisites() -> None:
    require(
        shutil.which("docker") is not None,
        "Docker CLI unavailable. Provision a permitted local Linux Engine and Compose plugin; see infra/README.md.",
    )
    # Docker gives DOCKER_CONTEXT precedence over DOCKER_HOST. Mirror that rule.
    selected_context = os.environ.get("DOCKER_CONTEXT")
    endpoint = (
        run(
            [
                "docker",
                "context",
                "inspect",
                selected_context,
                "--format",
                "{{.Endpoints.docker.Host}}",
            ]
        )
        if selected_context
        else os.environ.get("DOCKER_HOST")
        or run(
            ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"]
        )
    )
    require(
        endpoint.startswith(("unix://", "npipe://")),
        "Refusing a remote Docker endpoint",
    )
    require(
        run(
            [
                "docker",
                "info",
                "--format",
                "{{.OSType}}",
            ],
            timeout=15,
        )
        == "linux",
        "A reachable Linux Docker Engine is required",
    )
    version = run(["docker", "version", "--format", "{{.Server.Version}}"])
    require(
        int(version.split(".")[0]) >= 28,
        "Docker Engine 28+ required for localhost port isolation fixes",
    )
    run(["docker", "compose", "version"])


def isolated_config(config: dict, project: str) -> dict:
    test = deepcopy(config)
    test["name"] = project
    test["networks"] = {"local": {"internal": True}}
    for service in test["services"].values():
        service["ports"] = []
        for volume in service.get("volumes", []):
            if isinstance(volume, dict):
                volume["source"] = str((MANIFEST.parent / volume["source"]).resolve())
    for secret in test["secrets"].values():
        secret["file"] = str((MANIFEST.parent / secret["file"]).resolve())
    return test


def persistence(config: dict) -> None:
    project = "marketpulse-check-" + uuid.uuid4().hex
    require(
        not run(
            [
                "docker",
                "ps",
                "-aq",
                "--filter",
                "label=com.docker.compose.project=" + project,
            ]
        ),
        "Test project already exists",
    )
    require(
        not run(
            [
                "docker",
                "volume",
                "ls",
                "-q",
                "--filter",
                "label=com.docker.compose.project=" + project,
            ]
        ),
        "Test volumes already exist",
    )
    require(
        not run(
            [
                "docker",
                "network",
                "ls",
                "-q",
                "--filter",
                "label=com.docker.compose.project=" + project,
            ]
        ),
        "Test network already exists",
    )
    (ROOT / "tmp").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix="stack-check-", dir=ROOT / "tmp"
    ) as directory:
        manifest = Path(directory) / "compose.json"
        manifest.write_text(
            json.dumps(isolated_config(config, project)), encoding="utf-8"
        )
        stack = Stack(manifest, project)
        try:
            print(
                "Starting isolated test project (no host ports or development volumes).",
                flush=True,
            )
            stack.compose("up", "-d", "--wait", "--wait-timeout", "180", timeout=300)
            stack.check(config, published=False)
            token = uuid.uuid4().hex
            stack.sql(
                f"CREATE TABLE p1t04_probe (value text PRIMARY KEY); INSERT INTO p1t04_probe VALUES ('{token}');"
            )
            require(
                stack.redis("SET", "p1t04_probe", token) == "OK", "Redis write failed"
            )
            experiment = json.loads(
                stack.http(
                    "/api/2.0/mlflow/experiments/create",
                    "POST",
                    json.dumps({"name": "p1t04-" + token}).encode(),
                )
            )["experiment_id"]
            artifact = "/api/2.0/mlflow-artifacts/artifacts/p1t04/" + token + ".txt"
            stack.http(artifact, "PUT", token.encode(), "text/plain")
            for action in ("restart", "recreate"):
                print(f"Checking persistence after {action}.", flush=True)
                if action == "restart":
                    stack.compose("restart", timeout=120)
                    stack.compose(
                        "up", "-d", "--wait", "--wait-timeout", "180", timeout=240
                    )
                else:
                    stack.compose(
                        "up",
                        "-d",
                        "--force-recreate",
                        "--wait",
                        "--wait-timeout",
                        "180",
                        timeout=240,
                    )
                stack.check(config, published=False)
                require(
                    stack.sql("SELECT value FROM p1t04_probe;") == token,
                    "Postgres persistence failed",
                )
                require(
                    stack.redis("GET", "p1t04_probe") == token,
                    "Redis persistence failed",
                )
                stored = json.loads(
                    stack.http(
                        "/api/2.0/mlflow/experiments/get?experiment_id="
                        + str(experiment)
                    )
                )
                require(
                    stored["experiment"]["name"] == "p1t04-" + token,
                    "MLflow metadata persistence failed",
                )
                require(
                    stack.http(artifact) == token, "MLflow artifact persistence failed"
                )
        finally:
            # This name is generated here, collision-checked, and never user-supplied.
            try:
                stack.compose("down", "--volumes", "--timeout", "30", timeout=120)
            except StackError:
                print(
                    f"Cleanup failed for disposable project {project}; inspect its resources manually.",
                    file=sys.stderr,
                )
                raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--static",
        action="store_true",
        help="Offline manifest policy checks only; not Compose/runtime validation",
    )
    modes.add_argument(
        "--persistence",
        action="store_true",
        help="Start/restart/recreate/remove an isolated synthetic test stack",
    )
    args = parser.parse_args()
    try:
        config = json.loads(MANIFEST.read_text(encoding="utf-8"))
        validate_config(config)
        if args.static:
            print(
                "PASS: offline infrastructure policy checks only; no Compose or runtime validation."
            )
            return 0
        prerequisites()
        Stack().compose("config", "--quiet")
        if args.persistence:
            persistence(config)
        else:
            Stack().check(config)
        print(
            "PASS: local infrastructure"
            + (
                " and isolated restart/recreation persistence."
                if args.persistence
                else " health, versions, authentication and pgvector."
            )
        )
        return 0
    except (StackError, OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        message = (
            str(exc)
            if isinstance(exc, StackError)
            else "Invalid infrastructure configuration or response; inspect local files/services"
        )
        print("FAIL: " + message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
