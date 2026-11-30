---
title: "wal: position, volume and archiving"
description: "Investigate WAL position, volume, retention and archive backlog."
weight: 120
aliases: ["/docs/reference/archive/"]
---

> Historical evidence retains original command names, operation IDs, PIDs and counters. Old routes inside captures are not current recipes; use section 2. JSON operation IDs remain compatible. Renaming a page does not upgrade untested branches to passed.

## 1. When to run (scope & boundaries)

`kbdiag wal` reports WAL directory volume, settings and retention clues. `wal archive` checks recent archiver success/failure and `.ready` backlog. `checkpoint` shows the last checkpoint, cumulative checkpoint/bgwriter writes and related settings.

High WAL volume can relate to write rate, checkpoint recycling, replication slots or delayed archiving; no single metric proves the cause. Checkpoint counts are cumulative and do not alone prove checkpoints are too frequent.

## 2. Common recipes

```bash
kbdiag wal
kbdiag wal archive
kbdiag checkpoint
kbdiag wal --json
```

`archive` focuses on archiver state and oldest `.ready` age. `checkpoint` compares checkpoint, bgwriter and backend counters.

## 3. SQL executed & production impact

Reads server WAL, archive status, checkpoint/bgwriter statistics and settings. It does not manipulate WAL files, issue CHECKPOINT or clear the archive queue. Counters accumulate since stats reset; check the reset window in output.

On a standby, checkpoint counters represent restartpoint attempts. Do not compare them directly with primary checkpoint counts or apply primary ratios. An archive `.ready` backlog is evidence to investigate, not a reason to delete files manually.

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

### Historical supplement: archive

Captured on 2026-10-07 (UTC+08) on a local KingbaseES V008R006C009B0014 primary and standby, database `test`, using `~/kbdiag` built from Go source commit `96c874f` (static linux/amd64 binary). This is lab evidence, not production validation. No fault was injected. The primary's WAL archiving was already failing in the lab (its `archive_command` runs `sys_rman archive-push`, and the last success was 21 days earlier), so the WARN below is what the lab really looks like; why it fails was not investigated for this page, because kbdiag does not read the server log. Values belong to this capture only.

### Usage

```text
kbdiag archive [--json]
```

No options of its own. Connection options are the same as for [`session`]({{< relref "/docs/reference/session" >}}).

### Primary: archiving is failing

```bash
~/kbdiag wal archive
echo EXIT_CODE=$?
```

```text
archive  WARN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:20:55+08:00)

[WARN] archive.failing  archiving is failing: the last attempt failed (0000000300000000000000A3, 6s ago) and the last success was 21d 3h ago (0000000300000000000000A2); 22590 failures since the statistics reset. WAL that is not archived stays in sys_wal and is missing from the backups
  verify: kbdiag space  # how big sys_wal has grown; why archive_command fails is in the server log (log_directory)

settings
  archive_mode     always
  archive_command  export TZ=Asia/Shanghai;/home/kingbase/cluster/install/kingbase/bin/sys_rman --config /rman/kbbr_repo/sys_rman.conf --stanza=kingbase archive-push %p
  archive_timeout  0 (off)

archiver  (counting since 2026-09-15 23:12:34)
  archived  35     last 0000000300000000000000A2  21d 3h ago
  failed    22590  last 0000000300000000000000A3  6s ago

waiting: 38 .ready, 174 .done  (oldest .ready 21d 3h)
EXIT_CODE=1
```

- `archive.failing` (WARN) fires when the last attempt failed: the last failure is later than the last success, or there has never been a success. WAL that is not archived stays in `sys_wal` and is missing from the backups, but the business keeps running, so it is a WARN.
- `settings` shows `archive_mode`, `archive_command` and `archive_timeout`. kbdiag first excludes what is switched off on purpose: `archive_mode=off` is never judged, and `archive_mode=on` on a standby is not judged either, because a standby does not archive unless the mode is `always`.
- `archiver` is the server's archiver statistics, counted since the statistics reset time: how many succeeded and failed, and the last WAL file and how long ago for each.
- `waiting` counts `.ready` files (WAL waiting to be archived) and `.done` files, and how long the oldest `.ready` has waited. It is display only: it must not change the verdict.
- The `verify` line points to `kbdiag space` (how big `sys_wal` has grown). The reason the command fails is only in the server log (`log_directory`).
- An empty `archive_command` is not judged: the PostgreSQL documentation says WAL then stays until a command is set, but this was not checked on KingbaseES, so the text only writes `(empty)`.

### Standby

```bash
~/kbdiag wal archive
echo EXIT_CODE=$?
```

```text
archive  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-10-07T17:21:02+08:00)

settings
  archive_mode     always
  archive_command  export TZ=Asia/Shanghai;/home/kingbase/cluster/install/kingbase/bin/sys_rman --config /rman/kbbr_repo/sys_rman.conf --stanza=kingbase archive-push %p
  archive_timeout  0 (off)

archiver  (counting since 2026-10-07 16:49:26)
  archived  38  last 0000000300000000000000C8  2m 17s ago
  failed    0

waiting: 0 .ready, 212 .done
EXIT_CODE=0
```

The standby runs with `archive_mode=always`, so it archives too. It counts since its own start, and here it succeeds and has nothing waiting, so it is OK.

### Without privileges

```bash
PGPASSWORD=... ~/kbdiag --host 127.0.0.1 -U kbdiag_ro archive
echo EXIT_CODE=$?
```

```text
archive  WARN  (KingbaseES V008R006C009B0014, primary, kbdiag_ro@remote, 2026-10-07T17:21:09+08:00)

[WARN] archive.failing  archiving is failing: the last attempt failed (0000000300000000000000A3, 20s ago) and the last success was 21d 3h ago (0000000300000000000000A2); 22590 failures since the statistics reset. WAL that is not archived stays in sys_wal and is missing from the backups
  verify: kbdiag space  # how big sys_wal has grown; why archive_command fails is in the server log (log_directory)

settings
  archive_mode     always
  archive_command  export TZ=Asia/Shanghai;/home/kingbase/cluster/install/kingbase/bin/sys_rman --config /rman/kbbr_repo/sys_rman.conf --stanza=kingbase archive-push %p
  archive_timeout  0 (off)

archiver  (counting since 2026-09-15 23:12:34)
  archived  35     last 0000000300000000000000A2  21d 3h ago
  failed    22590  last 0000000300000000000000A3  20s ago

waiting: skipped  (insufficient_privilege 42501: permission denied for function sys_ls_archive_statusdir)
EXIT_CODE=1
```

`kbdiag_ro` cannot call `sys_ls_archive_statusdir`, so `waiting` is `skipped`. That probe is display only and is not allowed to change the verdict. The finding itself comes from the statistics view, which this account can read.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | OK |
| 1 | WARN: the last archive attempt failed |
| 3 | UNKNOWN: data not collected or not visible |
| 64 | Usage error |
| 69 | Cannot connect |

[Back to the manual]({{< relref "/docs/reference" >}})

## 5. What to do next

| Signal | Next step |
|---|---|
| WAL is unexpectedly large or keeps growing | Compare retention holders with `kbdiag slots` and archive progress with `kbdiag wal archive` |
| Archiver fails or `.ready` accumulates | Check archive_command, destination path/capacity and database logs |
| Checkpoint/bgwriter distribution looks unusual | Compare reset window, write rate and settings; do not change parameters from cumulative counts alone |
