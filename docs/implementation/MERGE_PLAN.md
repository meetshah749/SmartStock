# Integration and merge policy

## Approved development database upgrade completed

The user explicitly approved the reviewed operation on 4 December 2026. No local app
or worker was running. A fresh online backup was created at
research-artifacts/backups/20261204T072623Z/pre-migration.sqlite and rehearsed again.
The additive schema was then applied to the actual existing local database. All
20 original application tables retain identical row hashes/counts; the resulting
schema has38 application tables. Integrity and schema equality passed before
adopting Alembic head f7c9b3642d66; final alembic check passed. No existing rows were
reset or deleted. SMTP remained disabled. The private approved-adoption-result.json
beside the fresh backup records the result. Earlier approval-pending/unmodified
source paragraphs below describe the state before this explicit approval/execution.

PR 10 and PR 11 are merged. The historical parent-branch stack is resolved. The current
completion branch is modernization/remaining-phases, based on integrated main
ae80b49545913e73f10821c79ab1ff681c7af171. User authorization includes Playwright and
merging PRs after checks; no routine permission is required.

Review the completion diff and secret scan, commit the backend/frontend/documentation
batches, push and create the completion PR against main. Required GitHub jobs are
backend, frontend and isolated PostgreSQL18. Browser checks were executed locally;
workflow_dispatch can also run them explicitly. Merge the exact reviewed head only
after all required jobs pass, then fetch and fast-forward local main to origin/main.
Always inspect actual remote status; this document is the durable procedure and
does not substitute for the PR's recorded state.

Database approval is separate: the user specifically requires approval before the
existing development DB changes. Additive migration f7c9b3642d66 and clone rehearsal
are verified, but the original unmanaged source is unmodified. MIGRATION_PLAN.md
contains the backup, preservation evidence and proposed controlled adoption.
