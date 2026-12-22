"""CI policy regression probes."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("validate_ci", ROOT / "scripts/validate_ci.py")
ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci)


class PolicyTests(unittest.TestCase):
    def test_policy_mutations(self):
        original = json.loads((ROOT / ".github/workflows/quality.yml").read_text())
        ci.validate(original)
        for mutation in ["permissions", "trigger", "pin", "credentials", "skip", "paid", "install"]:
            w = copy.deepcopy(original)
            job = w["jobs"]["quality"]
            if mutation == "permissions":
                w["permissions"] = {"contents": "write"}
            elif mutation == "trigger":
                w["on"]["pull_request_target"] = {}
            elif mutation == "pin":
                job["steps"][0]["uses"] = "actions/checkout@main"
            elif mutation == "credentials":
                job["steps"][0]["with"]["persist-credentials"] = True
            elif mutation == "skip":
                job["steps"][4]["continue-on-error"] = True
            elif mutation == "paid":
                job["env"]["PAID_PROVIDERS_ENABLED"] = "true"
            else:
                job["steps"][3]["run"] = "npm install"
            with self.subTest(mutation=mutation), self.assertRaises(AssertionError):
                ci.validate(w)
