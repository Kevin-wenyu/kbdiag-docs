---
title: "space: filesystem and database capacity"
description: "Review data/WAL/tablespace filesystems, database sizes and WAL retention clues."
weight: 15
---

> **Live evidence (2026-11-29)**: V8/V9 real S1–S6, S8 and S9 fault injection and controlled stress completed; S7 permissions/compatibility were separately verified read-only. Section 4 is node-specific: primary injections are not credited to standbys. Excerpts preserve actual PIDs/counters, with sensitive values sanitized; snapshot values are not fixed thresholds.

---

## 1. When to run (scope & boundaries)

`kbdiag space` summarizes filesystems containing the data directory, `sys_wal` and tablespace directories (same filesystems are grouped), WAL file count/size, databases and tablespaces. Disk `statfs` is local-only; remotely, `space.disk` is `not_applicable`.

The only space FAIL rule is free space below one WAL segment on the filesystem containing the data directory or WAL directory, reported as `space.disk_full` per filesystem. Other values are descriptive; missing, remote-inapplicable or privilege-masked data must not be read as OK.

---

## 2. Common recipes

```bash
kbdiag space
kbdiag space --json
kbdiag --host /tmp -p 54321 space
```

A local Unix socket can read local filesystems. Hosts and ports may be forwarded; confirm that the connection reaches the database host before relying on disk measurements.

---

## 3. SQL executed & production impact

Filesystem capacity comes from local `statfs`; WAL, database and tablespace accounting reads database system views/catalogs. Collection is read-only; it does not walk application table contents or remove WAL/archive files.

The free-space threshold is one WAL segment, not a fixed percentage. Interpret WAL directory size together with `max_wal_size`, `wal_keep_segments`, replication slots and archive state; exceeding one soft limit alone does not prove a problem. Failure to read one tablespace must not erase conclusions about other filesystems.

---

## 4. Reading the output & dual-version validation matrix

Review grouped filesystem totals/free space for data, WAL and tablespaces, then WAL count/size, database sizes and tablespace sizes. Remote `not_applicable` differs from skipped/redacted privilege gaps. Free space below one WAL segment on the data or WAL filesystem raises FAIL.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S5: disk/WAL/database/tablespace view OK/0 during inactive-slot test. Free disk checked above 2 GiB before stress; no disk-fill injection. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Prior space smoke retained; no standby disk-fill injection. Remote statfs is not_applicable when the target filesystem is inaccessible locally. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S5: disk/WAL/database/tablespace view OK/0 during inactive-slot test. Free disk checked above 2 GiB before stress; no disk-fill injection. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Prior space smoke retained; no standby disk-fill injection. Remote statfs is not_applicable when the target filesystem is inaccessible locally. |
| Remote `space.disk` | `not_applicable` | Local statfs does not apply. |


### 4.1 Real output examples and evidence scope

Sources are clean captures under local `/tmp/kbdiag-live-examples/v8/` and `v9/`, cross-checked with JSON and exit codes. Integrated code baseline: `ca116f2` (contains `a5ecce8` and `8ffcefb`). Excerpts select relevant sections; values are not invented and untested fault branches are not marked passed.

**V8 live excerpt** — `v8/s5-space.txt`, code `a5ecce8`.

```text
[OVERVIEW]
  OK | space
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:34:41Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[DISK]
  1 filesystem
  holds                used     size    free    use
  data_directory, wal  7743 MB  128 GB  120 GB  6%
[WAL]
  6 files, 80 MB
  max_wal_size       1024 MB
  wal_keep_segments  0 bytes  (0 x 16 MB)
```

**V9 live excerpt** — `v9/s5-space.txt`, code `8ffcefb`.

```text
[OVERVIEW]
  OK | space
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:32:26Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[DISK]
  1 filesystem
  holds                used   size    free   use
  data_directory, wal  31 GB  128 GB  97 GB  24%
[WAL]
  63 files, 992 MB
  max_wal_size       1024 MB
  wal_keep_segments  0 bytes  (0 x 16 MB)
```

The lab used 2c4g VMs and four paced clients for 28 seconds. No disk filling, connection saturation, large lock storm, long soak, live wraparound or expiry fault was attempted. These paths remain not_run or L1/L2_only; system-account injection does not replace the separate S7 permission matrix.

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Data/WAL filesystem has less than one WAL segment free | `kbdiag wal` to inspect WAL/checkpoints, then free space through approved operations |
| WAL volume keeps growing | `kbdiag ha slots` to check retention slots and `kbdiag wal archive` for backlog |
| Tablespace is short on space | Check its mount, capacity and filesystem |
| Remote disk is not_applicable | Run locally on the database host before assessing filesystem capacity |
