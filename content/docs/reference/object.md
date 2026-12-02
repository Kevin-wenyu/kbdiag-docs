---
title: "object"
description: "Inventory database objects by schema and inspect tables, indexes, and sequences."
weight: 90
aliases: ["/docs/reference/obj/", "/docs/reference/table/", "/docs/reference/top-objects/", "/docs/reference/seq/"]
---

Survey the current database with `object` (`summary`), then inspect `object table [name]`, `object index [name]`, or `object seq [name]`. Repeat `--schema` to target specific schemas, or `--all-schemas` to include system schemas.

## Usage

```bash
kbdiag object                                     # schema & type summary (est. sizes)
kbdiag object summary --schema app --exact --exact-budget 20
kbdiag object table --schema app --by=dead        # list tables (size|rows|dead|seq_scan)
kbdiag object table app.orders                    # 6-clue single-table diagnostic
kbdiag object index --schema app --unused         # zero-scan indexes (review only)
kbdiag object seq --schema app                    # sequences ordered by range used
```

- Uses catalog page estimates (`relpages`) by default without locking tables; `--exact` uses `pg_table_size` / `pg_relation_size` up to `--exact-budget`. Exceeding the budget marks `[COVERAGE]` `UNKNOWN` (`exit 3`) rather than silent partial numbers.
- Single-table `object table <name>` respects SQL quoting (`'"Orders"'`) and `--schema` scope; no automatic `DROP INDEX` or `VACUUM` runs.

## Example output

```text
obj.tables  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    db=test, 2026-12-02T15:34:53Z)

[SCOPE]
  scope=current database, schemas=kb_obj_day3

[TABLES]  4 rows  by=dead
  +- kb_obj_day3.orders [none]
     > size: self=64 kB subtree=64 kB exact=-
     > tuples: est=500 live=500 dead=250 seq_scans=3
  +- kb_obj_day3.events [parent]
     > size: self=0 bytes subtree=16 kB exact=-
     > tuples: est=150 live=0 dead=0 seq_scans=0
  +- kb_obj_day3.events_p1 [leaf]
     > size: self=8192 bytes subtree=8192 bytes exact=-
     > tuples: est=99 live=99 dead=0 seq_scans=0

[NEXT]
  kbdiag object table '"kb_obj_day3"."orders"' # drill one table
  kbdiag object index --schema 'kb_obj_day3' # inspect indexes
```

- **`object table <name>`** shows 6 clues (`SIZE / STORAGE`, `VACUUM / ANALYZE`, `INDEX HEALTH`, `HOT UPDATES`, `SEQUENTIAL SCANS`, `FREEZE / XMIN HORIZON`) plus per-index definitions and persistence (`permanent` / `unlogged` / `temporary`).
- **Standby caveat**: table and index scan counters are node-local; `object index --unused` on a standby reports `UNKNOWN` (`exit 3`), and `object seq` cannot read restricted sequence values as non-monitoring users (`UNKNOWN`).

## Alerts & next steps

| Condition | Level | Next step |
|---|---|---|
| Dead tuples above autovacuum limit (`autovacuum=off`) | `WARN` | `kbdiag vacuum`, `kbdiag lock` |
| Invalid index (`indisvalid = false` / `!indisready`) | `WARN` | `kbdiag object table <table>` |
| Exhausted non-cycling sequence (`left = 0`) | `FAIL` | Run the printed `ALTER SEQUENCE` / type upgrade plan |
