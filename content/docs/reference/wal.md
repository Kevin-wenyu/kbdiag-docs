---
title: "wal: WAL, archiving and checkpoints"
description: "Investigate WAL volume/retention, archive backlog and checkpoint/bgwriter balance."
weight: 205
---

> **Evidence baseline**: Command smoke tests ran on barn KES V8/V9 primaries and standbys; section 4 lists exact builds, tested paths and untested branches. Only listed paths are marked `passed`; untested scenarios remain `L1/L2_only` or `not_applicable`.

---

## 1. When to run (scope & boundaries)

`kbdiag wal` reports WAL directory volume, settings and retention clues. `wal archive` checks recent archiver success/failure and `.ready` backlog. `wal checkpoint` shows the last checkpoint, cumulative checkpoint/bgwriter writes and related settings.

High WAL volume can relate to write rate, checkpoint recycling, replication slots or delayed archiving; no single metric proves the cause. Checkpoint counts are cumulative and do not alone prove checkpoints are too frequent.

---

## 2. Common recipes

```bash
kbdiag wal
kbdiag wal archive
kbdiag wal checkpoint
kbdiag wal --json
```

`archive` focuses on archiver state and oldest `.ready` age. `checkpoint` compares checkpoint, bgwriter and backend counters.

---

## 3. SQL executed & production impact

Reads server WAL, archive status, checkpoint/bgwriter statistics and settings. It does not manipulate WAL files, issue CHECKPOINT or clear the archive queue. Counters accumulate since stats reset; check the reset window in output.

On a standby, checkpoint counters represent restartpoint attempts. Do not compare them directly with primary checkpoint counts or apply primary ratios. An archive `.ready` backlog is evidence to investigate, not a reason to delete files manually.

---

## 4. Reading the output & dual-version validation matrix

Read WAL volume together with `max_wal_size`, `wal_keep_segments`, archive state and slot retention. A persistent `.ready` backlog plus a last failure newer than success (or no success) calls for checking archive command and server logs. Compare `buffers_checkpoint`, `buffers_clean`, `buffers_backend` and `maxwritten_clean` with the stats reset window and workload.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; Live `wal`, `wal archive` and `wal checkpoint` passed (exit 0); archive backlog/checkpoint pressure scenarios were not injected (`L1/L2_only`). |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Live `wal`, `wal archive` and `wal checkpoint` passed (exit 0); archive backlog/checkpoint pressure scenarios were not injected (`L1/L2_only`). |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; Live `wal`, `wal archive` and `wal checkpoint` passed (exit 0); archive backlog/checkpoint pressure scenarios were not injected (`L1/L2_only`). |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Live `wal`, `wal archive` and `wal checkpoint` passed (exit 0); archive backlog/checkpoint pressure scenarios were not injected (`L1/L2_only`). |
| Standby checkpoint | `passed` | Command ran; output reports restartpoint attempts, so primary ratios do not apply. |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| WAL is unexpectedly large or keeps growing | Compare retention holders with `kbdiag ha slots` and archive progress with `kbdiag wal archive` |
| Archiver fails or `.ready` accumulates | Check archive_command, destination path/capacity and database logs |
| Checkpoint/bgwriter distribution looks unusual | Compare reset window, write rate and settings; do not change parameters from cumulative counts alone |
