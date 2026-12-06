---
title: "vacuum: dead tuples and autovacuum"
linkTitle: "vacuum"
description: "Check dead tuples, autovacuum thresholds, running vacuums, and global switches in the current database."
weight: 100
aliases: ["/docs/reference/maint/"]
---

Inspects `sys_stat_user_tables`, `pg_class.reloptions`, `sys_stat_progress_vacuum`, and autovacuum switches in the current database. Read-only: never executes `VACUUM`.

## Usage

```bash
kbdiag vacuum
kbdiag vacuum --schema app --limit 20
kbdiag vacuum --all-schemas
kbdiag vacuum --json
```

## Key Options

| Option | Effect |
|---|---|
| `--schema name` | Limit tables to specific schema(s) (repeatable; conflicts with `--all-schemas`) |
| `--all-schemas` | Include system schemas such as `sysmac`, `sys_hm`, `kdb_schedule` |
| `--limit N` | Show at most N tables (default `20`, `0` for unlimited; judges all tables in scope) |
| `--json` | Emit structured JSON (`vacuum.tables`, `vacuum.progress`, `vacuum.settings`) |

## Verdict & Reading Output

- **`WARN` (`exit=1`)**: `vacuum.disabled` (`autovacuum` or `track_counts` is off) or `vacuum.table_disabled` (table exceeded `threshold + scale_factor * reltuples` with `autovacuum_enabled=off`).
- **`UNKNOWN` (`exit=3`)**: `vacuum.settings` / `vacuum.progress` failed/skipped (including standby settings errors) or `track_counts=off` skipped table stats.
- **`OK` (`exit=0`)**: switches are on and no disabled table exceeds threshold; `due=yes` with `autovacuum=on` is normal queue behavior, not a fault. On standbys, table stats and running vacuums are `not_applicable`.

## Example (KES V9 Primary, `COLUMNS=80`)

```text
vacuum  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, db=test,
    2026-12-06T15:17:58Z)

SCOPE
-----
  schemas=non-system (current database; pass --schema or --all-schemas)

SETTINGS
--------
  autovacuum   : on  (3 workers, naptime 1m 0s)
  track_counts : on
  threshold    : 50 + 0.2 x reltuples
  No running vacuum operations observed

TABLES IN TEST
--------------
  1, most dead tuples first
  row 1
    table           : public.kbdiag_s1_lock_target
    dead            : 0
    live            : 0
    threshold       : 50
    due             : -
    autovacuum      : on
    last autovacuum : never
    last vacuum     : never
```

## Related Commands

- [`kbdiag freeze`]({{< relref "/docs/reference/freeze" >}}) — XID / multixact age and wraparound headroom
- [`kbdiag txn`]({{< relref "/docs/reference/txn" >}}) — oldest transaction holding back dead-tuple cleanup
- [`kbdiag slots`]({{< relref "/docs/reference/slots" >}}) — replication slots retaining old `xmin`
