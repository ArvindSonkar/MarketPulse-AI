# Persistent development instructions

## Start every session

1. Read this file, then [README.md](README.md) and [MASTER_PLAN.md](docs/development/MASTER_PLAN.md). Read and follow [ENGINEERING_STANDARDS.md](docs/development/ENGINEERING_STANDARDS.md) proportionately to the authorized task.
2. Read [DEVELOPMENT_STATE.md](docs/development/DEVELOPMENT_STATE.md), [TASK_TRACKER.md](docs/development/TASK_TRACKER.md), and [HANDOVER.md](docs/development/HANDOVER.md).
3. Read the current phase document linked from the tracker. During bootstrap, use the P0-T01 definition in the tracker; before Phase 01, read [PHASE_01.md](docs/development/phases/PHASE_01.md).
4. Inspect `git status --short --branch`, `git diff`, `git diff --cached`, the current branch and recent commits. Inspect relevant untracked files too; Git diff does not show them. An unborn branch has no HEAD.
5. Identify the first incomplete task whose dependencies are COMPLETED and verifiable. Resume existing incomplete work rather than reimplementing completed functionality. Reconcile conflicting source/documentation evidence first.
6. Mark the selected task IN_PROGRESS in both its definition and tracker. Update DEVELOPMENT_STATE.md and HANDOVER.md BEFORE modifying implementation files.
7. Execute one bounded task at a time. The current user request determines authorized scope. Bootstrap permission does not authorize Phase 01.

## During implementation and task completion

8. Persist progress after every meaningful change, including partial implementation, failures and changed assumptions; do not wait for session end.
9. Run relevant tests and the task's acceptance commands before marking COMPLETED. Never claim unexecuted tests passed. Future commands in phase documents are contracts, not evidence that code or tests exist.
10. Update the task definition, TASK_TRACKER.md, DEVELOPMENT_STATE.md, HANDOVER.md, SESSION_LOG.md, relevant KNOWN_ISSUES.md entries, and CHANGELOG.md after every task. Update README/ROADMAP when implementation claims change. Run `python scripts/validate_workflow.py` to check documentation consistency.
11. Stop at the task boundary and report changes, validation, blockers and the next task. Never automatically start the next phase. Do not expand a bounded task merely because another task is ready.

## Status rules

Only use NOT_STARTED, IN_PROGRESS, COMPLETED, BLOCKED or FAILED_VALIDATION for task status. Definitions in phase documents (and P0-T01 in the tracker) are detailed contracts; the tracker is the status index and must agree with them.

- NOT_STARTED -> IN_PROGRESS only when dependencies are verified and scope is authorized.
- IN_PROGRESS -> COMPLETED only after acceptance criteria and relevant checks pass.
- IN_PROGRESS -> FAILED_VALIDATION when a required check fails; record command, error and next fix.
- Any unfinished task -> BLOCKED when an external prerequisite prevents progress; name the blocker and resolution.
- FAILED_VALIDATION/BLOCKED -> IN_PROGRESS when work can resume. Preserve previous failure evidence in the log.
- If a completed claim is disproved, reopen it as FAILED_VALIDATION (or BLOCKED if verification cannot proceed), record evidence and reassess dependent tasks. Do not silently retain an invalid completion claim.

## Interruption recovery

1. Inspect Git status and both staged and unstaged diffs; read untracked implementation files.
2. Read the last persisted state and find IN_PROGRESS tasks (also inspect FAILED_VALIDATION/BLOCKED tasks).
3. Compare actual code, configuration and tests with recorded progress. Repository contents are the source of truth; a status alone never proves completion.
4. Preserve existing implementation and unrelated user changes. Identify unfinished implementation and validation.
5. Resume from the last verifiable checkpoint; avoid repeating completed work unnecessarily.
6. When source and documentation disagree, inspect implementation and run relevant validation before reconciling the documents.
7. Update state, handover, tracker and session log with the recovered evidence BEFORE continuing.

## Git and data safety

- Never overwrite unrelated user changes or discard uncommitted changes without approval.
- Never force push or rewrite Git history. Never push to GitHub without explicit approval.
- Use small local commits for completed, validated tasks only when authorized. Stage explicit paths; inspect staged diff and exclude unrelated changes.
- Suggested format: `docs: initialize development workflow [P0-T01]` or `feat: initialize backend [P1-T02]`.
- If interrupted before completion, preserve the working tree and record the checkpoint. A commit is not required to persist documentation.
- Never commit secrets, actual credentials, private financial data, datasets or model binaries. `.env.example` contains placeholders only. Ignore rules do not remove already tracked secrets; inspect staged content.
- Keep all paid integrations disabled by default. Never perform paid API calls without explicit approval; a configured key alone is not authorization.
- Never implement automated real-money trading. Groww is planned for explicitly approved data access only; no order placement adapters, routes, workers or credentials for execution.
- Default operation must require zero additional subscriptions. Do not silently fall back to paid providers. Provider legality, license, quotas and retention must be verified before integration.
- Never fabricate test results, implementation status, token usage or quota. Do not download models or install dependencies unless within the authorized task.

## Repository-specific notes

The bootstrap and scaffold exist, and P1-T02 adds a minimal backend with tests. P1-T03 adds a dashboard shell and server-side connectivity boundary. P1-T04 adds the validated local PostgreSQL/pgvector, Redis and MLflow stack on Rancher Desktop Moby; P1-T05 adds verified offline/hosted CI and P1-T06 adds opt-in authenticated readiness. Phase 02 adds offline provider contracts, gates and optional adapters; live integrations remain disabled. Migrations and workers remain planned. Use the current inventory and exact next steps in HANDOVER.md; run foundation validation in default mode after application initialization. If this sandbox reports dubious Git ownership, use the documented command-scoped exception for this specific inspected repository; do not set a wildcard or change global settings.
