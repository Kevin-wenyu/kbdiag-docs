---
title: "progress: running maintenance and index builds"
linkTitle: "progress"
description: "Inspect running VACUUM, CREATE INDEX, CLUSTER / VACUUM FULL, and KES CHECKPOINT operations."
weight: 60
---

Reads `sys_stat_progress_vacuum`, `sys_stat_progress_create_index`, `sys_stat_progress_cluster`, and `sys_stat_progress_checkpoint` across the instance. Read-only: never starts or cancels maintenance operations.

> Phase progress reflects only the current stage (for example, block scan or sort), not total ETA. `ANALYZE` and base backups have no progress views in KES V8R6/V9.

## Usage

```bash
kbdiag progress
kbdiag progress --json
```

## Key Options

| Option | Effect |
|---|---|
| `--json` | Emit structured JSON (`progress.list`, `progress.checkpoint`) |

## Verdict & Reading Output

- **`OK` (`exit=0`)**: Both progress probes succeeded without redacted rows. When `CREATE INDEX CONCURRENTLY` is waiting on older transactions, a `NEXT` hint points to `kbdiag lock`.
- **`UNKNOWN` (`exit=3`)**: A progress view failed/timed out or rows were hidden from non-monitoring users (`REDACTED` (`progress.list.phase`)). Incomplete probes never claim no operations are running.

## Example (KES V9 Primary, `COLUMNS=80`)

```text
progress  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, db=test,
    2026-12-06T15:17:52Z)
  No running operations observed (collected progress views only)
```

## Related Commands

- [`kbdiag lock`]({{< relref "/docs/reference/lock" >}}) — inspect blockers when `CREATE INDEX CONCURRENTLY` waits on older transactions
- [`kbdiag vacuum`]({{< relref "/docs/reference/vacuum" >}}) — current-database dead tuples and autovacuum switches
- [`kbdiag checkpoint`]({{< relref "/docs/reference/checkpoint" >}}) — background writer, fsync, and checkpoint intervals
