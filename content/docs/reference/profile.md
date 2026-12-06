---
title: "profile: bounded time-window activity delta"
linkTitle: "profile"
description: "Sample WAL throughput, sys_stat_database deltas, and active wait distribution over a bounded window."
weight: 75
---

Sample real-time database activity over a short, bounded interval (`1s` to `60s`, default `10s`) on a `1s` cadence, separating live deltas from cumulative startup counters. Read-only: runs lightweight point snapshots (`sys_stat_database`, WAL LSN, `sys_stat_activity`) with zero schema or config changes.

## Usage

```bash
kbdiag profile                    # sample 10s window (default)
kbdiag profile --duration 30s     # widen observation window (1s..60s)
kbdiag profile --duration 5s --json  # emit machine-readable delta & wait JSON
```

## Key Options

| Option | Effect |
|---|---|
| `--duration <d>` | Sampling window length (`1s` to `60s`, default `10s`; requires `--total-timeout >= duration + 3s`, or raise `--total-timeout` when profiling for >10s) |
| `--json` | Emit structured JSON (`profile.window`, `profile.db_delta`, `profile.waits`) plus `FINDINGS` |

## Verdict & Reading Output

- **`WARN` (`exit=1`)**:
  - Deadlocks (`deadlocks > 0`) observed inside the `profile.db_delta` window (`profile.deadlocks`).
  - Temporary file spill reaching `>= 64 MiB` total or `>= 10 MiB/s` during the window (`profile.temp_spill`).
  - Active `Lock:*` waits observed in `>= 3` samples with max state age `>= 10s` (`profile.lock_waits`; note that `max_age` is measured from `now() - state_change` in `sys_stat_activity`).
- **`UNKNOWN` (`exit=3`)**: Partial/interrupted sampling window (`SIGINT` or `--total-timeout`), missed/failed sampling ticks or WAL LSN queries, mid-window primary/standby role flip, disabled stats collectors, invalid per-database deltas (`stats_reset` or created/dropped database), or masked wait observations from non-monitoring users.
- **Honest accounting**:
  - `WINDOW` distinguishes `complete`, `interrupted` (`Ctrl+C`), and `timeout`, always computing partial WAL and database deltas against actual monotonic elapsed time from `t0` to the last valid tick.
  - `DATABASE DELTA` covers all databases (`sys_stat_database`), paired by `datid` + `stats_reset`, and notes clearly that counters include diagnostic polling queries.
  - `WAIT SAMPLES` reports instance-wide active/waiting observations excluding `kbdiag` itself, while counting idle, background, masked, and untracked observations separately in `counted_only`.

## Example (KES V9 Primary, `--duration 3s`)

```text
profile  WARN  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    2026-12-06T12:20:45Z)

WINDOW
------
  window   : 3.0s / 3.0s  (4/4 samples, complete)
  wal      : 37 kB generated (12 kB/s, primary, instance-wide)
  settings : track_activities=on, track_counts=on, track_io_timing=off

DATABASE DELTA (ALL DATABASES, INCLUDES DIAGNOSTIC QUERIES)
-----------------------------------------------------------
  database         valid  conn/pk  commit/s  rollbk    hit%  temp  deadlk  io_time
  ---------------  -----  -------  --------  ------  ------  ----  ------  -------
  kbdiag_lab_shop  yes      17/17      85.9       0  100.0%     0       0        -
  esrep            yes        4/4      13.7       0  100.0%     0       0        -
  test             yes        1/1       4.7       0  100.0%     0       0        -
  kbdiag_lab_crm   yes        1/1       2.0       0  100.0%     0       0        -

WAIT SAMPLES (INSTANCE-WIDE, EXCL. SELF)
----------------------------------------
  wait_event          state                observations  peak  max_age
  ------------------  -------------------  ------------  ----  -------
  Lock:relation       active                         20     5   9m 32s
  Client:ClientRead   idle in transaction            12     3   9m 32s
  Lock:transactionid  active                          4     1   9m 31s
  (no wait event)     active                          2     1   4h 34m
  IO:WALSync          active                          1     1       0s
  counted_only : 49 idle, 33 background

FINDINGS
--------
  [WARN] profile.lock_waits  lock waits observed in 4 samples (peak 6 sessions, max wait age 571.6s)

NEXT
----
  kbdiag -h '/tmp' -p 54321 -U 'system' -d 'test' lock --tree  # inspect active blocking chain and holders
```

## Related Commands

- [`kbdiag sql`]({{< relref "/docs/reference/sql" >}}) — rank cumulative `sys_stat_statements` workload over time
- [`kbdiag session`]({{< relref "/docs/reference/session" >}}) — inspect current sessions, SQL text, and instantaneous waits
- [`kbdiag lock`]({{< relref "/docs/reference/lock" >}}) — expand lock blocking chains surfaced during the window
