---
title: "status: first-glance instance overview"
description: "Quickly inspect role, replication, uptime, connections, database sizes and local disk."
weight: 5
---

> **Evidence baseline**: Command smoke tests ran on barn KES V8/V9 primaries and standbys; section 4 lists exact builds, tested paths and untested branches. Only listed paths are marked `passed`; untested scenarios remain `L1/L2_only` or `not_applicable`.

---

## 1. When to run (scope & boundaries)

Run `kbdiag status` after connecting to check full version/mode, primary/standby role, replication summary, uptime, ordinary-user connection headroom, database sizes and local data-directory disk. It is a first-glance overview, not a lock tree, transaction or archive deep dive.

It judges two conditions: inability of ordinary users to connect is `inst.connections` FAIL; a standby not receiving WAL is `inst.upstream` WARN. On a primary, upstream is `not_applicable`. A remote connection cannot read local disk, so disk is `not_applicable`, not evidence of healthy capacity.

---

## 2. Common recipes

```bash
kbdiag status
kbdiag status --json
kbdiag --host 127.0.0.1 -U monitor status
```

A local Unix socket or a connection known to target the intended node can read local disk. With a proxy or port forward, verify the actual endpoint even if the host appears to be localhost.

---

## 3. SQL executed & production impact

Reads instance identity, upstream/downstream replication state, database connections/sizes and available local disk information. Collection is read-only over one connection; it does not scan application tables, switch roles or repair issues. A remote connection does not pretend that server paths provide local statfs results.

Exhausted ordinary-user connections raise FAIL. A standby with no receiver, a non-streaming receiver, or a last message older than `wal_receiver_timeout` raises WARN. Other missing or privilege-masked data keeps its UNKNOWN/missing semantics.

---

## 4. Reading the output & dual-version validation matrix

Confirm version, `database_mode`, role and endpoint first. Then review connection headroom, replication, uptime, database sizes and free disk. `OK` only means these two rules did not fire; it does not certify locks, transactions or archiving.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; Live `status` smoke test passed (exit 0); `--json status` parsed and `--debug status` emitted identify/probe metadata. Ordinary-user connection failure and a standby that stops receiving WAL were not induced (`L1/L2_only`). |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Live `status` smoke test passed (exit 0); `--json status` parsed and `--debug status` emitted identify/probe metadata. Ordinary-user connection failure and a standby that stops receiving WAL were not induced (`L1/L2_only`). |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; Live `status` smoke test passed (exit 0). Ordinary-user connection failure and a standby that stops receiving WAL were not induced (`L1/L2_only`). |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Live `status` smoke test passed (exit 0). Ordinary-user connection failure and a standby that stops receiving WAL were not induced (`L1/L2_only`). |
| Remote disk probe | `not_applicable` | Cannot read the target host’s local statfs. |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Connections exhausted/ordinary users cannot connect | Check limits and session sources, then use `kbdiag sessions` to find consumers |
| Standby is not receiving WAL | `kbdiag ha repl` to inspect receiver, state and last message |
| Disk space is low | `kbdiag space` to inspect filesystems for data, WAL and tablespaces |
| Database/replication summary looks unusual | Drill into `kbdiag ha` and `kbdiag wal` |
