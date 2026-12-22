"""Create local-only credentials once; never print or overwrite existing secrets."""

import os
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("postgres_password", "redis_password", "redis_acl")


def initialize(directory: Path) -> bool:
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    existing = [directory.joinpath(name).exists() for name in NAMES]
    if any(existing):
        if not all(existing):
            raise ValueError(
                "Partial secret set exists; restore it without rotating database credentials."
            )
        print("Local secret files already exist; preserved without changes.")
        return False
    postgres, redis = secrets.token_hex(32), secrets.token_hex(32)
    values = (postgres + "\n", redis + "\n", f"user default on >{redis} ~* &* +@all\n")
    for name, value in zip(NAMES, values):
        # Parent is private on Linux; files must be readable by container service UIDs.
        descriptor = os.open(
            directory / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644
        )
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(value)
        os.chmod(directory / name, 0o644)
    print("Created ignored local credentials. No values were printed.")
    return True


def main() -> int:
    try:
        initialize(ROOT / "infra" / "secrets")
        return 0
    except (OSError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
