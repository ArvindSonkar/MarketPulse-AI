"""Validate repository workflow metadata using only the Python standard library.

Run from any directory: python scripts/validate_workflow.py
This validates documentation contracts and safe example defaults, not application
correctness, provider permissions or the absence of every possible secret.
"""

from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
DEV = Path("docs/development")
STATUSES = {"NOT_STARTED", "IN_PROGRESS", "COMPLETED", "BLOCKED", "FAILED_VALIDATION"}
TASK_ID = r"P\d+-T\d{2}"
FIELDS = (
    "Description", "Dependencies", "Implementation scope", "Expected deliverables",
    "Acceptance criteria", "Validation commands", "Status", "Known blockers",
)
REQUIRED = [
    Path(name) for name in ("AGENTS.md", "README.md", "ROADMAP.md", "CHANGELOG.md", ".gitignore", ".env.example")
] + [DEV / name for name in (
    "MASTER_PLAN.md", "DEVELOPMENT_STATE.md", "TASK_TRACKER.md", "SESSION_LOG.md",
    "HANDOVER.md", "KNOWN_ISSUES.md",
)] + [DEV / "phases" / f"PHASE_{number:02d}.md" for number in range(1, 13)]


def task_blocks(content):
    """Return task headers/bodies, stopping at the next level-two heading."""
    return re.findall(r"^## (P\d+-T\d{2}) [^\n]+\n(.*?)(?=^## |\Z)", content, re.M | re.S)


def field(body, name):
    match = re.search(r"^- " + re.escape(name) + r": *(.*)$", body, re.M)
    return match.group(1).strip() if match else None


def git(*args, input_text=None):
    # Scoped to this inspected checkout; never modifies global Git configuration.
    return subprocess.run(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", *args],
        cwd=ROOT, input=input_text, text=True, capture_output=True, check=False,
    )


def validate():
    errors = []

    def require(condition, message):
        if not condition:
            errors.append(message)

    for path in REQUIRED:
        require((ROOT / path).is_file(), f"Missing required file: {path.as_posix()}")
    if errors:
        return errors, 0

    docs = {path: (ROOT / path).read_text(encoding="utf-8") for path in REQUIRED if path.suffix == ".md"}
    tracker = docs[DEV / "TASK_TRACKER.md"]
    definitions = {}
    for path, content in docs.items():
        if path != DEV / "TASK_TRACKER.md" and path.parent != DEV / "phases":
            continue
        blocks = task_blocks(content)
        require(bool(blocks), f"No task definitions in {path.as_posix()}")
        for task_id, body in blocks:
            require(task_id not in definitions, f"Duplicate definition: {task_id}")
            for name in FIELDS:
                value = field(body, name)
                require(value is not None and (bool(value) or name == "Validation commands"), f"{task_id}: missing/empty {name}")
            status = field(body, "Status")
            require(status in STATUSES, f"{task_id}: invalid status {status!r}")
            dependency_text = field(body, "Dependencies") or ""
            deps = re.findall(TASK_ID, dependency_text)
            require(dependency_text == "None" or re.fullmatch(TASK_ID + r"(?:, " + TASK_ID + r")*", dependency_text), f"{task_id}: invalid dependencies")
            require(len(deps) == len(set(deps)), f"{task_id}: duplicate dependencies")
            require(bool(re.search(r"- Validation commands:\s*```powershell\n\S[\s\S]*?\n```", body)), f"{task_id}: missing validation command block")
            if path.parent == DEV / "phases":
                phase = int(path.stem.split("_")[1])
                require(task_id.startswith(f"P{phase}-"), f"{task_id}: wrong phase document")
            definitions[task_id] = (status, deps)

    rows = {}
    for line in tracker.splitlines():
        if not re.match(r"\| P\d+-T\d{2} \|", line):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        require(len(cells) == 5, f"Malformed tracker row: {line}")
        if len(cells) != 5:
            continue
        task_id, _, deps_text, status, _ = cells
        require(task_id not in rows, f"Duplicate tracker entry: {task_id}")
        rows[task_id] = (status, re.findall(TASK_ID, deps_text))
    require(set(rows) == set(definitions), "Tracker IDs and detailed task IDs differ")
    for task_id, (status, deps) in definitions.items():
        require(rows.get(task_id) == (status, deps), f"{task_id}: tracker status/dependencies disagree with definition")
        for dep in deps:
            require(dep in definitions, f"{task_id}: unknown dependency {dep}")
            require(dep != task_id, f"{task_id}: self dependency")
            if status in {"IN_PROGRESS", "COMPLETED"}:
                require(definitions.get(dep, (None, []))[0] == "COMPLETED", f"{task_id}: active/completed with incomplete dependency {dep}")

    visited, active = set(), set()

    def visit(task_id):
        if task_id in active:
            errors.append(f"Dependency cycle at {task_id}")
            return
        if task_id in visited or task_id not in definitions:
            return
        active.add(task_id)
        for dep in definitions[task_id][1]:
            visit(dep)
        active.remove(task_id)
        visited.add(task_id)

    for task_id in definitions:
        visit(task_id)

    state = docs[DEV / "DEVELOPMENT_STATE.md"]
    for name in (
        "Last updated", "Current phase", "Current task", "Current task status", "Last completed task",
        "Next recommended task", "Current Git branch", "Last verified commit", "Files currently being modified",
        "Implementation progress", "Last successful validation", "Pending validation", "Known blockers",
    ):
        require(bool(field(state, name)), f"State missing {name}")
    current = re.search(TASK_ID, field(state, "Current task") or "")
    require(bool(current), "State must identify the current task ID")
    if current:
        require(current[0] in definitions, "State current task is unknown")
        require(definitions.get(current[0], (None, []))[0] == field(state, "Current task status"), "State current task status disagrees with tracker")
    next_task = re.search(TASK_ID, field(state, "Next recommended task") or "")
    if next_task:
        require(next_task[0] in definitions, "State next task is unknown")
    else:
        require((field(state, "Next recommended task") or "").startswith("None"), "State must identify next task or None")

    # Check repository-relative Markdown links. External URLs are not fetched.
    for path, content in docs.items():
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", content):
            if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                continue
            target_path = target.split("#", 1)[0]
            require((ROOT / path.parent / target_path).exists(), f"Broken local link in {path}: {target}")
        require(not any(line.rstrip() != line for line in content.splitlines()), f"Trailing whitespace in {path}")

    env = {}
    for line in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        require("=" in line, f"Malformed environment example line: {line.split('=')[0]}")
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        require(key not in env, f"Duplicate example setting: {key}")
        env[key] = value
    defaults = {
        "PAID_PROVIDERS_ENABLED": "false", "PAID_API_CALLS_APPROVED": "false",
        "PAID_API_BUDGET_INR": "0", "TRADING_MODE": "paper", "LIVE_TRADING_ENABLED": "false",
        "MARKET_DATA_PROVIDER": "free", "NEWS_PROVIDER": "gdelt_rss",
        "LLM_PROVIDER": "ollama", "EMBEDDING_PROVIDER": "ollama",
    }
    for key, value in defaults.items():
        require(env.get(key) == value, f"Unsafe/missing example default: {key}")
    for key in ("OPENAI_API_KEY", "GROWW_API_KEY", "GROWW_API_SECRET", "GROWW_ACCESS_TOKEN", "FREE_MARKET_DATA_API_KEY", "AUTH_SECRET"):
        require(env.get(key) == "", f"Example credential must be blank: {key}")
    require("REPLACE_LOCALLY" in env.get("DATABASE_URL", ""), "Example database password must remain a placeholder")

    # No probe files are created. --no-index also checks patterns for tracked paths.
    ignored = [
        ".env", ".env.local", "backend/.env.production", "config/credentials.json", "certs/server.key",
        "secrets/token.txt", "private/portfolio.json", "financial-data/holdings.json", "data/prices.json",
        "datasets/history.parquet", "volumes/postgres/PG_VERSION", "pgdata/base/1", "redis-data/dump.rdb",
        "backups/snapshot.sql.gz", "local.sqlite3", "models/weights.json", "model-artifacts/model.ubj",
        "mlruns/0/meta.yaml", "mlartifacts/model.bin", "weights.gguf", "weights.safetensors", "model.pkl",
        "node_modules/pkg/index.js", "frontend/.next/build.js", "backend/.venv/pyvenv.cfg",
        "backend/__pycache__/app.pyc", "dist/app.js", "coverage/report.html", "logs/app.log",
        "backend/tests/fixtures/synthetic/.env", "backend/tests/fixtures/synthetic/server.key",
    ]
    visible = [
        ".env.example", "backend/.env.example", "AGENTS.md", "README.md", "backend/app/models/stock.py",
        "backend/tests/fixtures/synthetic/prices.csv", "backend/migrations/001.sql", "frontend/package-lock.json",
    ]
    # Avoid a generic 'models/' rule swallowing Python source packages.
    try:
        result = git("check-ignore", "--no-index", "--stdin", "-z", input_text="\0".join(ignored + visible) + "\0")
        require(result.returncode in (0, 1), f"Git ignore check failed: {result.stderr.strip()}")
        actual = set(result.stdout.split("\0"))
        for name in ignored:
            require(name in actual, f"Sensitive/generated path not ignored: {name}")
        for name in visible:
            require(name not in actual, f"Source/example path incorrectly ignored: {name}")
    except OSError as exc:
        errors.append(f"Git is required for ignore validation: {exc}")

    return errors, len(definitions)


def main():
    errors, count = validate()
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(f"PASS: {len(REQUIRED)} required files; 12 phases; {count} task contracts; statuses/dependencies/state; local links; safe example defaults; Git ignore probes.")
    print("Documentation validation only. Application tests and live provider checks are outside this validator.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
