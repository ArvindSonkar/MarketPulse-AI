"""Offline failure/safety tests; these do not substitute for Docker acceptance."""

import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_local_stack as checks
import init_local_stack as setup


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(checks.MANIFEST.read_text(encoding="utf-8"))

    def test_checked_in_manifest(self):
        checks.validate_config(self.config)

    def test_rejects_unsafe_policy_mutations(self):
        mutations = [
            lambda c: c["services"]["postgres"].update(ports=["5432:5432"]),
            lambda c: c["services"]["redis"].update(image="redis:latest"),
            lambda c: c["services"]["redis"].update(privileged=True),
            lambda c: c["services"]["redis"].update(network_mode="host"),
            lambda c: c["networks"]["local"].update(internal=False),
            lambda c: c["networks"]["local"]["driver_opts"].update(
                {"com.docker.network.bridge.host_binding_ipv4": "0.0.0.0"}
            ),
            lambda c: c["volumes"]["postgres_data"].update(external=True),
            lambda c: c["services"]["postgres"]["environment"].update(
                POSTGRES_PASSWORD="synthetic-only"
            ),
            lambda c: c["services"]["mlflow"]["environment"].update(
                PAID_PROVIDERS_ENABLED="true"
            ),
            lambda c: c["services"]["mlflow"]["environment"].update(
                MLFLOW_DISABLE_TELEMETRY="false"
            ),
            lambda c: c["services"]["postgres"]["volumes"][1].update(source="/etc"),
            lambda c: c["services"]["mlflow"]["healthcheck"].update(disable=True),
            lambda c: c["services"]["mlflow"].update(mem_limit=None),
        ]
        for mutate in mutations:
            with self.subTest(mutation=mutations.index(mutate)):
                config = deepcopy(self.config)
                mutate(config)
                with self.assertRaises(checks.StackError):
                    checks.validate_config(config)

    def test_disposable_project_uses_no_host_ports_or_external_volumes(self):
        test = checks.isolated_config(self.config, "marketpulse-check-test")
        self.assertEqual(test["name"], "marketpulse-check-test")
        self.assertEqual(test["networks"], {"local": {"internal": True}})
        for service in test["services"].values():
            self.assertEqual(service["ports"], [])
            for mount in service["volumes"]:
                if isinstance(mount, dict):
                    self.assertTrue(Path(mount["source"]).is_absolute())
        self.assertTrue(all(not v for v in test["volumes"].values()))
        self.assertNotEqual(self.config["services"]["postgres"]["ports"], [])
        for secret in test["secrets"].values():
            self.assertTrue(Path(secret["file"]).is_absolute())


class SecretTests(unittest.TestCase):
    def test_repeated_setup_preserves_credentials_and_acl_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "secrets"
            self.assertTrue(setup.initialize(directory))
            original = {name: (directory / name).read_bytes() for name in setup.NAMES}
            self.assertFalse(setup.initialize(directory))
            self.assertEqual(
                original,
                {name: (directory / name).read_bytes() for name in setup.NAMES},
            )
            password = original["redis_password"].decode().strip()
            self.assertEqual(len(password), 64)
            self.assertIn(">" + password, original["redis_acl"].decode())
            self.assertNotEqual(
                original["postgres_password"], original["redis_password"]
            )

    def test_partial_credentials_are_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            existing = directory / "postgres_password"
            existing.write_text("synthetic-existing", encoding="utf-8")
            with self.assertRaises(ValueError):
                setup.initialize(directory)
            self.assertEqual(existing.read_text(encoding="utf-8"), "synthetic-existing")
            self.assertFalse((directory / "redis_password").exists())


class FailureTests(unittest.TestCase):
    def test_requested_bindings_do_not_prove_active_publication(self):
        requested = {"5432/tcp": [{"HostIp": "127.0.0.1", "HostPort": "5432"}]}
        container = {
            "HostConfig": {"PortBindings": requested},
            "NetworkSettings": {"Ports": {"5432/tcp": None}},
        }
        self.assertNotEqual(checks.active_bindings(container), requested)
        container["NetworkSettings"]["Ports"] = requested
        self.assertEqual(checks.active_bindings(container), requested)

    @patch(
        "check_local_stack.socket.create_connection", side_effect=ConnectionRefusedError
    )
    def test_host_connection_refusal_fails(self, _):
        with self.assertRaises(ConnectionRefusedError):
            checks.host_network()

    @patch("check_local_stack.shutil.which", return_value=None)
    def test_missing_docker_fails(self, _):
        with self.assertRaisesRegex(checks.StackError, "Docker CLI unavailable"):
            checks.prerequisites()

    @patch.dict(
        "os.environ", {"DOCKER_HOST": "tcp://remote.invalid:2375", "DOCKER_CONTEXT": ""}
    )
    @patch("check_local_stack.shutil.which", return_value="docker")
    @patch("check_local_stack.run")
    def test_remote_engine_refused_before_contact(self, run, _):
        with self.assertRaisesRegex(checks.StackError, "remote Docker"):
            checks.prerequisites()
        run.assert_not_called()

    @patch.dict(
        "os.environ",
        {"DOCKER_HOST": "unix:///var/run/docker.sock", "DOCKER_CONTEXT": "remote"},
    )
    @patch("check_local_stack.shutil.which", return_value="docker")
    @patch("check_local_stack.run", return_value="ssh://remote.invalid")
    def test_context_precedence_cannot_bypass_remote_guard(self, run, _):
        with self.assertRaisesRegex(checks.StackError, "remote Docker"):
            checks.prerequisites()
        self.assertEqual(run.call_count, 1)

    @patch("check_local_stack.run", return_value="")
    def test_failed_test_start_cleans_only_generated_project(self, _):
        config = json.loads(checks.MANIFEST.read_text(encoding="utf-8"))
        calls = []

        def compose(stack, *args, **kwargs):
            calls.append((stack.project, args))
            if args[0] == "up":
                raise checks.StackError("synthetic startup failure")
            return ""

        with (
            patch.object(checks.Stack, "compose", compose),
            self.assertRaisesRegex(checks.StackError, "startup failure"),
        ):
            checks.persistence(config)
        self.assertEqual(len(calls), 2)
        self.assertTrue(calls[0][0].startswith("marketpulse-check-"))
        self.assertEqual(calls[0][0], calls[1][0])
        self.assertEqual(calls[1][1], ("down", "--volumes", "--timeout", "30"))

    @patch("check_local_stack.subprocess.run")
    def test_subprocess_failure_redacts_output(self, run):
        run.return_value = subprocess.CompletedProcess(
            ["docker"], 1, "synthetic-secret", "synthetic-secret"
        )
        with self.assertRaises(checks.StackError) as error:
            checks.run(["docker", "info"])
        self.assertNotIn("synthetic-secret", str(error.exception))

    @patch(
        "check_local_stack.subprocess.run",
        side_effect=subprocess.TimeoutExpired("docker", 1),
    )
    def test_timeout_fails(self, _):
        with self.assertRaises(checks.StackError):
            checks.run(["docker", "info"], timeout=1)

    @patch("check_local_stack.Stack.compose", return_value="")
    def test_absent_stack_is_not_healthy(self, _):
        with self.assertRaisesRegex(checks.StackError, "three project containers"):
            checks.Stack().check({})

    @patch("check_local_stack.run", return_value="existing-container")
    def test_disposable_collision_does_not_start_or_delete(self, run):
        with patch.object(checks.Stack, "compose") as compose:
            with self.assertRaisesRegex(checks.StackError, "already exists"):
                checks.persistence({})
            compose.assert_not_called()


if __name__ == "__main__":
    unittest.main()
