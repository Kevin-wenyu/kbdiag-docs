---
title: "space: filesystem and database capacity"
description: "Review data/WAL/tablespace filesystems, database sizes and WAL retention clues."
weight: 15
---

> **Evidence baseline**: Command smoke tests ran on barn KES V8/V9 primaries and standbys; section 4 lists exact builds, tested paths and untested branches. Only listed paths are marked `passed`; untested scenarios remain `L1/L2_only` or `not_applicable`.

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
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; Live `space` passed (exit 0); local statfs/WAL/data accounting ran as OS user `kingbase`, DB user `system`. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Live `space` passed (exit 0); local statfs/WAL/data accounting ran as OS user `kingbase`, DB user `system`. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; Live `space` passed (exit 0); local statfs/WAL/data accounting ran as OS user `kingbase`, DB user `system`. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Live `space` passed (exit 0); local statfs/WAL/data accounting ran as OS user `kingbase`, DB user `system`. |
| Remote `space.disk` | `not_applicable` | Local statfs does not apply. |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Data/WAL filesystem has less than one WAL segment free | `kbdiag wal` to inspect WAL/checkpoints, then free space through approved operations |
| WAL volume keeps growing | `kbdiag ha slots` to check retention slots and `kbdiag wal archive` for backlog |
| Tablespace is short on space | Check its mount, capacity and filesystem |
| Remote disk is not_applicable | Run locally on the database host before assessing filesystem capacity |
