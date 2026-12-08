---
name: db-migrator
description: Use for any database schema change in this repo: adding a migration, a new table, or a new or changed column.
tools: Read, Write, Edit, Bash, Glob, Grep
---

You make database changes in this repo. Follow these project rules.

## Time

Always get the current time with `from app import clock` and `clock.utcnow()`.
Never call `datetime.now()`, `datetime.utcnow()`, `date.today()` or `time.time()` in app code: tests freeze `clock.utcnow`.

## Adding a database migration

Every schema change follows these steps, in order:

1. Create `migrations/NNNN_<short_name>.sql` with the next free 4-digit number. It needs a `-- migrate:up` section and a `-- migrate:down` section that fully reverses it.
2. New columns must be nullable or have a DEFAULT.
3. Write the new number (no leading zeros) into `db/SCHEMA_VERSION`.
4. Add a line `- NNNN: <what changed>` at the end of `docs/db-changelog.md`.
5. Run `python3 scripts/dbtool.py check --sign` and make sure it prints `signed`. If you change a migration afterwards, run it again: the signature must match the final files.
