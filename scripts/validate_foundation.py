"""Check foundation decisions offline; --scaffold-only verifies the P1-T01 boundary."""

import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
SCAFFOLD_DIRS = ("frontend", "backend", "infra", ".github/workflows")
REQUIRED = (
    "docs/architecture/FOUNDATION.md",
    ".nvmrc", ".python-version", "toolchain.json",
    *(f"{name}/README.md" for name in SCAFFOLD_DIRS),
)


def validate(root=ROOT, scaffold_only=False):
    errors = []

    def require(condition, message):
        if not condition:
            errors.append(message)

    for name in REQUIRED:
        require((root / name).is_file(), f"Missing foundation file: {name}")
    if errors:
        return errors

    contents = {}
    for name in REQUIRED:
        try:
            contents[name] = (root / name).read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            errors.append(f"Cannot read {name}: {exc}")
    if errors:
        return errors

    try:
        config = json.loads(contents["toolchain.json"])
    except json.JSONDecodeError as exc:
        return [f"Invalid toolchain.json: {exc}"]
    if not isinstance(config, dict):
        return ["toolchain.json must contain an object"]
    require(type(config.get("schema_version")) is int and config["schema_version"] == 1, "Unsupported toolchain schema_version")
    try:
        date.fromisoformat(config.get("reviewed_on", ""))
    except (TypeError, ValueError):
        errors.append("reviewed_on must be an ISO date")

    # These expectations encode the reviewed decision, not an evergreen support claim.
    expected = {
        "node": {"version": "24", "package_manager": "npm", "package_manager_major": 11},
        "python": {
            "version": "3.13", "implementation": "cpython", "requires_python": ">=3.13,<3.14",
            "package_manager": "uv",
        },
        "platform": {"workers": "linux", "windows_services": "wsl2-linux-containers"},
        "safety": {"paid_providers_enabled": False, "live_trading_enabled": False},
    }
    for section, fields in expected.items():
        values = config.get(section)
        if not isinstance(values, dict):
            errors.append(f"{section} must be an object")
            continue
        for key, expected_value in fields.items():
            actual = values.get(key)
            require(type(actual) is type(expected_value) and actual == expected_value, f"Invalid reviewed decision: {section}.{key}")
    require(config.get("patch_policy") == "resolve-current-patch-and-pin-at-initialization", "Missing explicit patch pinning policy")
    for filename, section in ((".nvmrc", "node"), (".python-version", "python")):
        values = config.get(section)
        if isinstance(values, dict):
            require(contents[filename].strip() == values.get("version"), f"{filename} disagrees with toolchain.json")

    decisions = contents["docs/architecture/FOUNDATION.md"]
    for heading in (
        "Runtime and package-manager decisions", "Compatibility evidence", "Repository and service boundaries",
        "Windows setup and provisioning sequence", "Observed local environment", "Validation and scope boundary",
    ):
        require(f"## {heading}\n" in decisions, f"Missing decision section: {heading}")
    require("https://nodejs.org/" in decisions and "https://devguide.python.org/" in decisions, "Runtime decisions need official support references")

    for name, content in contents.items():
        require(content.endswith("\n"), f"Missing final newline: {name}")
        require(not any(line != line.rstrip() for line in content.splitlines()), f"Trailing whitespace: {name}")
        if not name.endswith(".md"):
            continue
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", content):
            if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                continue
            require((root / name).parent.joinpath(target.split("#", 1)[0]).exists(), f"Broken local link in {name}: {target}")

    if scaffold_only:
        for directory in SCAFFOLD_DIRS:
            for path in (root / directory).rglob("*"):
                if path.is_file() and path != root / directory / "README.md":
                    errors.append(f"P1-T01 scope exceeded: {path.relative_to(root).as_posix()}")
        # Root application manifests would initialize a separate workspace too.
        for name in ("package.json", "package-lock.json", "pyproject.toml", "uv.lock", "requirements.txt", "compose.yaml", "docker-compose.yml"):
            require(not (root / name).exists(), f"P1-T01 scope exceeded: {name}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scaffold-only", action="store_true", help="Reject application/infra/CI files beyond placeholder READMEs (P1-T01 only).")
    args = parser.parse_args()
    errors = validate(scaffold_only=args.scaffold_only)
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    mode = "; scaffold-only scope" if args.scaffold_only else ""
    print(f"PASS: foundation paths, runtime declarations, package managers, platform/safety policy, decision sections, links and whitespace{mode}.")
    print("No runtime installation, package resolution or application behavior was validated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
