---
title: "wal: WAL, archiving and checkpoints"
description: "Investigate WAL volume/retention, archive backlog and checkpoint/bgwriter balance."
weight: 205
---

> **Live evidence (2026-11-29)**: V8/V9 real S1–S6, S8 and S9 fault injection and controlled stress completed; S7 permissions/compatibility were separately verified read-only. Section 4 is node-specific: primary injections are not credited to standbys. Excerpts preserve actual PIDs/counters, with sensitive values sanitized; snapshot values are not fixed thresholds.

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
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S5: live WAL position, directory and retention evidence with inactive slot; WAL OK/0. S9 under-load WAL completed. No forced archive/WAL exhaustion. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Prior WAL/archive/checkpoint smoke retained; no standby WAL exhaustion or archive failure injected. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S5: live WAL position, directory and retention evidence with inactive slot; WAL OK/0. S9 under-load WAL completed. No forced archive/WAL exhaustion. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Prior WAL/archive/checkpoint smoke retained; no standby WAL exhaustion or archive failure injected. |
| Standby checkpoint | `passed` | Command ran; output reports restartpoint attempts, so primary ratios do not apply. |


### 4.1 Real output examples and evidence scope

Sources are clean captures under local `/tmp/kbdiag-live-examples/v8/` and `v9/`, cross-checked with JSON and exit codes. Integrated code baseline: `ca116f2` (contains `a5ecce8` and `8ffcefb`). Excerpts select relevant sections; values are not invented and untested fault branches are not marked passed.

**V8 live excerpt** — `v8/s5-wal.txt`, code `a5ecce8`.

```text
[OVERVIEW]
  OK | wal
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:34:40Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[POSITION]
  lsn   0/9943728
  file  000000010000000000000009
[SYS_WAL]
  6 files, 80 MB
[WHAT KEEPS WAL HERE]
  max_wal_size         1024 MB
  wal_keep_segments    0 bytes  (0 x 16 MB)
  slot kbdiag_w2_slot  -  (inactive: kbdiag slots)
  slot repmgr_slot_2   0 bytes  (active)
  archiving            0 .ready files waiting
```

**V9 live excerpt** — `v9/s5-wal.txt`, code `8ffcefb`.

```text
[OVERVIEW]
  OK | wal
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:32:24Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[POSITION]
  lsn   10/3B463F20
  file  00000001000000100000003B
[SYS_WAL]
  63 files, 992 MB
[WHAT KEEPS WAL HERE]
  max_wal_size         1024 MB
  wal_keep_segments    0 bytes  (0 x 16 MB)
  slot kbdiag_w2_slot  -  (inactive: kbdiag slots)
  slot repmgr_slot_2   0 bytes  (active)
  archiving            0 .ready files waiting
```

The lab used 2c4g VMs and four paced clients for 28 seconds. No disk filling, connection saturation, large lock storm, long soak, live wraparound or expiry fault was attempted. These paths remain not_run or L1/L2_only; system-account injection does not replace the separate S7 permission matrix.

---

## 5. What to do next

| Signal | Next step |
|---|---|
| WAL is unexpectedly large or keeps growing | Compare retention holders with `kbdiag ha slots` and archive progress with `kbdiag wal archive` |
| Archiver fails or `.ready` accumulates | Check archive_command, destination path/capacity and database logs |
| Checkpoint/bgwriter distribution looks unusual | Compare reset window, write rate and settings; do not change parameters from cumulative counts alone |
