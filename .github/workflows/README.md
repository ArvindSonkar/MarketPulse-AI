# Offline quality CI (P1-T05)

quality.yml is JSON-compatible YAML, parsed without a new YAML dependency. Ubuntu 24.04 runs SHA-pinned checkout/setup-python/setup-node v6 revisions verified using official GitHub tag refs on 2026-12-22. Checkout credentials are not persisted; contents: read is the only permission. No secrets, deployment, service containers, providers or paid calls. Pull requests use pull_request, never pull_request_target. Runs have a 20-minute timeout and cancel superseded runs.

Exact existing tools: CPython 3.13.18, uv 0.14.0, Node 24.24.0, npm 11.21.3. Locked uv sync and npm ci provision packages. Installation needs public registry access; offline refers to tests having no live provider requirements, not an air-gapped installation. No remote cache or artifact upload is configured.

scripts/quality_checks.json is shared configuration. After locked setup and selecting pinned Node on PATH, run `python scripts/run_quality.py` from the root. It translates backend executable paths/npm.cmd on Windows and stops on first failure. Checks include CI policy, workflow/foundation validators, stdlib infrastructure/policy tests, static infrastructure policy, backend tests/lint/format/types, frontend lint/types/tests/build. Existing package and backend configurations remain canonical. Browser/live infrastructure integration checks remain separately documented and are not required by P1-T05.

`python scripts/validate_ci.py` constrains triggers, permissions, action revisions, setup, required checks and safe environment. Policy mutation tests reject unsafe changes. Review both manifest and runner when changing checks; this validator is a repository guard, not a security sandbox for arbitrary pull-request code.

Local Windows equivalent checks PASS. Hosted P1-T05 run 51048583498 succeeded for commit 2bdad61. Uncommitted P1-T06 has local validation only. Review GitHub Actions billing/usage settings before publishing; no account settings were changed. The next authorized push/PR will validate P1-T06 on hosted CI. Runner OS images are maintained by GitHub, not immutable disk snapshots.

Phase 01 closure: P1-T06 COMPLETED with authenticated service readiness and real outage/recovery acceptance. Phase 01 COMPLETED (6/6). See [local runbook](../../docs/architecture/LOCAL_DEVELOPMENT.md). Phase 02 remains NOT_STARTED; separate authorization required. P1-T05 hosted run 51048583498 independently confirmed SUCCESS.
