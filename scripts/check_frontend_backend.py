"""Exercise the built Next.js boundary against real local FastAPI processes.

Run from repository root with Node 24 on PATH and backend/.venv installed.
Uses ephemeral loopback ports, synthetic configuration and no external services.
Every child process is stopped even when an assertion fails.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
SENTINEL = "SYNTHETIC_INTEGRATION_SECRET"


def port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def request(url: str) -> tuple[int, bytes, object]:
    try:
        response = urlopen(url, timeout=8)
    except HTTPError as error:
        response = error
    with response:
        return response.status, response.read(), response.headers


def wait_for(url: str, child: subprocess.Popen) -> None:
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        if child.poll() is not None:
            raise AssertionError("Temporary service exited before readiness")
        try:
            if request(url)[0] == 200:
                return
        except (OSError, URLError):
            pass
        time.sleep(0.2)
    raise AssertionError("Temporary service startup timed out")


def stop(child: subprocess.Popen) -> None:
    if child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=10)


def main() -> None:
    node = shutil.which("node")
    assert node, "Node 24 must be on PATH"
    version = subprocess.check_output([node, "--version"], text=True).strip()
    assert version.startswith("v24."), "Use the pinned Node 24 runtime"
    python = ROOT / "backend/.venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    assert python.is_file(), "Set up the locked backend environment first"
    assert (FRONTEND / ".next/BUILD_ID").is_file(), "Run the production build first"

    # No inherited backend credentials, dotenv selection, paid flags or secrets.
    keep = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA"}
    env = {key: value for key, value in os.environ.items() if key.upper() in keep}
    env.update(NEXT_TELEMETRY_DISABLED="1", OPENAI_API_KEY=SENTINEL, GROWW_ACCESS_TOKEN=SENTINEL)
    backend_port, frontend_port = port(), port()
    while frontend_port == backend_port:
        frontend_port = port()
    backend_url = f"http://127.0.0.1:{backend_port}"
    frontend_url = f"http://127.0.0.1:{frontend_port}"
    children: list[subprocess.Popen] = []
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0

    with tempfile.TemporaryFile() as log:
        def launch(args: list[str], extra: dict[str, str], cwd: Path) -> subprocess.Popen:
            child = subprocess.Popen(args, cwd=cwd, env=env | extra, stdout=log, stderr=log, creationflags=flags)
            children.append(child)
            return child

        backend_args = [str(python), "-m", "uvicorn", "marketpulse_api.main:create_app", "--factory", "--host", "127.0.0.1", "--port", str(backend_port)]
        frontend_args = [node, "node_modules/next/dist/bin/next", "start", "--hostname", "127.0.0.1", "--port", str(frontend_port)]

        def check_status(expected_http: int, expected: dict[str, str]) -> None:
            status, body, headers = request(frontend_url + "/api/backend-status?url=https://example.invalid")
            assert status == expected_http and json.loads(body) == expected
            assert headers.get("Cache-Control") == "no-store"
            assert SENTINEL.encode() not in body and backend_url.encode() not in body

        try:
            backend = launch(backend_args, {}, ROOT)
            wait_for(backend_url + "/health", backend)
            frontend = launch(frontend_args, {"BACKEND_API_BASE_URL": backend_url}, FRONTEND)
            wait_for(frontend_url, frontend)
            check_status(200, {"status": "connected", "scope": "service_only"})
            print("PASS: production Next.js -> real FastAPI, service-only readiness")
            stop(backend)
            check_status(503, {"status": "unavailable", "reason": "connection"})
            print("PASS: stopped backend returns safe unavailable response")
            backend = launch(backend_args, {"READINESS_REQUIRED_DEPENDENCIES": '["database"]'}, ROOT)
            wait_for(backend_url + "/health", backend)
            check_status(503, {"status": "degraded", "reason": "not_ready"})
            print("PASS: actual missing required database check returns safe degraded response")
            stop(backend)
            backend = launch(backend_args, {}, ROOT)
            wait_for(backend_url + "/health", backend)
            check_status(200, {"status": "connected", "scope": "service_only"})
            print("PASS: backend recovery is observed without rebuilding/restarting frontend")
            html = request(frontend_url)[1]
            assert SENTINEL.encode() not in html and backend_url.encode() not in html
            stop(frontend)
            frontend = launch(frontend_args, {"BACKEND_API_BASE_URL": "https://user:" + SENTINEL + "@example.invalid"}, FRONTEND)
            wait_for(frontend_url, frontend)
            check_status(503, {"status": "unavailable", "reason": "configuration"})
            print("PASS: unsafe configuration rejected and redacted without an outbound call")
            for path in (FRONTEND / ".next/static").rglob("*"):
                if path.is_file():
                    data = path.read_bytes()
                    assert all(marker not in data for marker in [SENTINEL.encode(), b"SYNTHETIC_BUILD_LEAK_SENTINEL", b"BACKEND_API_BASE_URL"]), path.name
            print("PASS: generated browser assets/HTML exclude server configuration and synthetic secrets")
        finally:
            for child in reversed(children):
                stop(child)
            assert all(child.poll() is not None for child in children)
            print("All temporary FastAPI/Next.js processes stopped")


if __name__ == "__main__":
    main()
