"""Validate the deliberately constrained JSON-compatible YAML CI contract."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def validate(workflow):
    assert set(workflow) == {"name", "on", "permissions", "concurrency", "jobs"}
    assert workflow["on"] == {"push": {"branches": ["main"]}, "pull_request": {}, "workflow_dispatch": {}}
    assert workflow["permissions"] == {"contents": "read"}
    assert set(workflow["jobs"]) == {"quality"}
    job = workflow["jobs"]["quality"]
    assert set(job) == {"runs-on", "timeout-minutes", "env", "steps"}
    assert job["runs-on"] == "ubuntu-24.04" and job["timeout-minutes"] == 20
    assert job["env"] == {"NEXT_TELEMETRY_DISABLED": "1", "PAID_PROVIDERS_ENABLED": "false", "LIVE_TRADING_ENABLED": "false"}
    steps = job["steps"]
    assert len(steps) == 5
    pins = ["actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803", "actions/setup-python@ece7cb06caefa5fff74198d8649806c4678c61a1", "actions/setup-node@249970729cb0ef3589644e2896645e5dc5ba9c38"]
    tooling = json.loads((ROOT / "toolchain.json").read_text())
    options = [{"persist-credentials": False}, {"python-version": tooling["python"]["resolved_version"]}, {"node-version": tooling["node"]["resolved_version"], "package-manager-cache": False}]
    for step, pin, option in zip(steps, pins, options):
        assert step == {"uses": pin, "with": option}
    assert steps[3] == {"name": "Locked tooling and dependencies", "run": "python -m pip install uv==0.14.0\nuv sync --project backend --locked\nnpm install --global npm@11.21.3\nnpm --prefix frontend ci --no-audit --no-fund"}
    assert steps[4] == {"name": "Shared quality checks", "run": "python scripts/run_quality.py"}
    checks = json.loads((ROOT / "scripts/quality_checks.json").read_text())
    for required in ["scripts/validate_ci.py", "scripts/validate_workflow.py", "scripts/validate_foundation.py", "pytest", "lint", "typecheck", "build"]:
        assert any(required in command for command in checks), required
    assert not any("secrets." in str(value) for value in workflow.values())


if __name__ == "__main__":
    validate(json.loads((ROOT / ".github/workflows/quality.yml").read_text()))
    print("PASS: pinned CI tools, locked installs, required checks and least permissions.")
