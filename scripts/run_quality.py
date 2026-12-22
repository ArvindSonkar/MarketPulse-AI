"""Run shared offline quality checks, stopping at the first failure."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    os.chdir(ROOT)
    os.environ["NEXT_TELEMETRY_DISABLED"] = "1"
    for command in json.loads((ROOT / "scripts/quality_checks.json").read_text()):
        if os.name == "nt":
            command[0] = command[0].replace("/.venv/bin/", "/.venv/Scripts/")
            if command[0] == "npm":
                command[0] = "npm.cmd"
        if command[0] == "python":
            command[0] = sys.executable
        print("Running: " + " ".join(command), flush=True)
        result = subprocess.run(command, check=False)
        if result.returncode:
            sys.exit(result.returncode)
