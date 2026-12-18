# Changelog

Only record actual repository changes. Planned functionality belongs in ROADMAP.md and phase documents.

## Unreleased — 2026-12-18

- Added minimal FastAPI application factory, typed safe configuration, liveness and bounded readiness responses [P1-T02].
- Added an isolated CPython 3.13.18 backend environment, uv 0.14.0 metadata and uv.lock; no global Python replacement.
- Added 33 offline tests, Ruff lint/format and strict mypy configuration. Verified real loopback startup, missing required checks and redacted startup failures; all smoke servers stopped.
- Recovered partially implemented P1-T02 after interruption, preserving existing source and correcting formatting/deprecated test-client dependency.
- Added repository scaffold READMEs for frontend, backend, infrastructure and CI [P1-T01].
- Added sourced foundation decisions, Node 24/CPython 3.13 selectors and toolchain.json; selected npm 11/uv with Linux workers and documented Windows setup. No runtimes or dependencies installed.
- Added a dependency-free foundation validator with optional scaffold-only scope enforcement; verified nine negative cases and later-source compatibility.
- Added persistent agent instructions, interruption recovery and task-boundary rules.
- Added project vision, 12 development phase specifications, task tracking, state, session log, handover and known issues.
- Added safe configuration placeholders and Git exclusions for secrets and generated/private artifacts.
- Added a dependency-free documentation validator.
- No market-intelligence features implemented; Phase 01 has the scaffold and minimal backend only. See [session log](docs/development/SESSION_LOG.md) for actual evidence and limitations.
