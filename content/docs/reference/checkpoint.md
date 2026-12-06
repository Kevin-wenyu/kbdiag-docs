---
title: "checkpoint: checkpoints, bgwriter, and buffer writes"
linkTitle: "checkpoint"
description: "Inspect the last checkpoint/restartpoint, cumulative bgwriter/backend buffer writes, average rates, and checkpoint GUCs."
weight: 130
---

Reads `sys_control_checkpoint()`, `sys_stat_bgwriter`, and checkpoint GUCs (`checkpoint_timeout`, `max_wal_size`, `checkpoint_completion_target`, `checkpoint_warning`, `log_checkpoints`). Read-only: never runs `CHECKPOINT`.

> Counters accumulate since `stats_reset`; on standbys, `checkpoints_timed` counts restartpoint attempts (one try every 15s when no new checkpoint record arrives) and does not compare directly with primary counts.

## Usage

```bash
kbdiag checkpoint
kbdiag checkpoint --json
```

## Key Options

| Option | Effect |
|---|---|
| `--json` | Emit structured JSON (`checkpoint.last`, `checkpoint.stats`, `checkpoint.settings`) |

## Verdict & Reading Output

- **`OK` (`exit=0`)**: All three probes succeeded (informational metrics — cumulative counters are shown, never turned into synthetic alarms).
- **`UNKNOWN` (`exit=3`)**: Any checkpoint probe failed, timed out, or lacked permission.
- **`NEXT` hints**: Guides to `kbdiag wal` when `checkpoints_req > checkpoints_timed` or `buffers_backend_fsync > 0`, and notes `log_checkpoints = on` when disabled.

## Example (KES V9 Primary, `COLUMNS=80`)

```text
checkpoint  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    2026-12-06T15:17:49Z)

LAST CHECKPOINT
---------------
  time : 2026-12-06T12:40:39Z  (2h 37m ago)
  redo : 10/53000028  (000000010000001000000053)

STATISTICS
----------
  window               : stats_reset=2026-12-05T14:35:42Z (1d 0h ago)
  checkpoints          : 120: 61 timed, 59 requested (49%; requested covers WAL
    volume, CHECKPOINT, base backups, promotion)
  write, sync time     : 17m 56s, 256 ms
  buffers written      : 32402: checkpointer 20101 (62%), bgwriter 0 (0%),
    backends and others 12301 (38%)
  buffers allocated    : 23006
  backend fsyncs       : 0
  bgwriter stopped     : 0 times at bgwriter_lru_maxpages
  window average rates : 0.001 checkpoints/s; 0.001 timed/s; 0.001 requested/s
  buffer rates         : 0.36 blocks/s written (checkpoint 0.23, bgwriter 0.00,
    backend 0.14); 0.26 blocks/s allocated

SETTINGS
--------
  checkpoint_timeout           : 5m 0s
  max_wal_size                 : 1024 MB
  checkpoint_completion_target : 0.5
  checkpoint_warning           : 30s
  log_checkpoints              : off

NEXT
----
  SHOW log_checkpoints
    # consider enabling log_checkpoints = on for timing and write/sync logs
```

## Related Commands

- [`kbdiag wal`]({{< relref "/docs/reference/wal" >}}) — inspect WAL footprint, `max_wal_size`, slots, and archiver retention
- [`kbdiag wal`]({{< relref "/docs/reference/wal" >}}) (`wal archive`) — check archiver success/failure and `.ready` queue
- [`kbdiag progress`]({{< relref "/docs/reference/progress" >}}) — inspect an in-progress `CHECKPOINT`
