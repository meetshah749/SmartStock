# Approved existing database upgrade and backup record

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

The user's4 December instruction explicitly requires approval before modifying the
existing development database. General full-access authorization does not override
this narrower instruction. No source schema/data/version modification has occurred.

## Preparation completed

`python -m scripts.prepare_migration` opens the configured SQLite source read-only,
uses SQLite's online backup API, and rehearses changes on a separate clone. Backup:
`research-artifacts/backups/20261204T065934Z/pre-migration.sqlite`. The adjacent
private manifest records the backup SHA256 and per-table row hashes/counts without
printing user records. Backup and manifest are ignored by Git.

The source has20 existing application tables and no Alembic revision. The isolated
clone's additive compatibility upgrade, integrity check and Alembic schema check
all passed. Every original table's row hash/count was unchanged. On the clone ONLY,
the fully matching schema was stamped at head to run the diagnostic check. The
existing database was never stamped. Isolated baseline-managed SQLite and
PostgreSQL18 migration tests also passed, including preservation/downgrade/reupgrade.

## Proposed sensitive operation after explicit approval

1. Stop the configured local app and all workers; keep the isolated manual workspace
   separate. Create another fresh timestamped online backup with the same script.
2. Confirm the source still matches the reviewed baseline. If it changed, repeat
   the rehearsal and preservation comparison before proceeding.
3. Apply the rehearsed additive compatibility schema to the source (missing tables
   and columns only). Verify all original row hashes/counts and integrity.
4. Only after schema equality is established, adopt managed history by stamping the
   source at `f7c9b3642d66`. Run `alembic check` and verify the recorded head. This is
   an explicit legacy-adoption operation, not blindly replaying CREATE TABLE baseline
   migrations on existing tables. Future changes can use normal Alembic upgrades.
5. Smoke-test existing login and preserved ledger/portfolio histories, then enable
   only the requested local services. SMTP remains disabled.

If any gate fails, stop before serving writes. With the app stopped, restore the
verified backup to the exact configured source path after preserving the failed
copy for diagnosis; do not delete either copy or reset the database. WAL/SHM files
must be handled with the app stopped, not copied from a running database. Never use
a destructive downgrade as a substitute for restoration of user data.

The manual fixture workspace requires no approval and remains independently usable.
