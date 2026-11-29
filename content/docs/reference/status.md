---
title: "status: first-glance instance overview"
description: "Quickly inspect role, replication, uptime, connections, database sizes and local disk."
weight: 5
---

> **Live evidence (2026-11-29)**: V8/V9 real S1–S6, S8 and S9 fault injection and controlled stress completed; S7 permissions/compatibility were separately verified read-only. Section 4 is node-specific: primary injections are not credited to standbys. Excerpts preserve actual PIDs/counters, with sensitive values sanitized; snapshot values are not fixed thresholds.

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
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S9: four paced clients for 28 s; status OK/0 during load and after cleanup. Connection exhaustion and receiver loss were not injected. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Final clean status/check OK/0; prior smoke retained. Standby overload and receiver-loss injections not run. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S9: four paced clients for 28 s; status OK/0 during load and after cleanup. Connection exhaustion and receiver loss were not injected. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Final clean status/check OK/0; prior smoke retained. Standby overload and receiver-loss injections not run. |
| Remote disk probe | `not_applicable` | Cannot read the target host’s local statfs. |


### 4.1 Real output examples and evidence scope

Sources are clean captures under local `/tmp/kbdiag-live-examples/v8/` and `v9/`, cross-checked with JSON and exit codes. Integrated code baseline: `ca116f2` (contains `a5ecce8` and `8ffcefb`). Excerpts select relevant sections; values are not invented and untested fault branches are not marked passed.

**V8 live excerpt** — `v8/s9-status.txt`, code `a5ecce8`.

```text
[OVERVIEW]
  OK | status
  KingbaseES V008R006C009B0014 | primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:34:58Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[INST.INFO]
  version         V008R006C009B0014
  data_directory  /data/kingbase/data
  port            54321
  start_time      2026-11-29 09:11:14  (up 6h 23m)
  connections     5 / 97  (max_connections 100 - superuser_reserved 3)
[INST.DOWNSTREAMS]
  1
  name   address      state      sync
  node2  <lab-ip>  streaming  async
[INST.UPSTREAM]
  not_applicable  (primary)
[INST.DATABASES]
  4, total 59 MB
  test      15 MB
  esrep     15 MB
  kingbase  15 MB
  security  14 MB
[INST.DISK  (FILESYSTEM OF DATA_DIRECTORY)]
  used  7743 MB / 128 GB  (6%)
  free   120 GB
...
```

**V9 live excerpt** — `v9/s9-status.txt`, code `8ffcefb`.

```text
[OVERVIEW]
  OK | status
  KingbaseES V009R002C016 | primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:40:44Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[INST.INFO]
  version         V009R002C016
  data_directory  /data/kingbase/data
  port            54321
  start_time      2026-11-29 09:11:19  (up 6h 29m)
  connections     6 / 97  (max_connections 100 - superuser_reserved 3)
[INST.DOWNSTREAMS]
  1
  name   address      state      sync
  node2  <lab-ip>  streaming  async
[INST.UPSTREAM]
  not_applicable  (primary)
[INST.DATABASES]
  5, total 26 GB
  oneta_demo  26 GB
  test        17 MB
  esrep       17 MB
  kingbase    16 MB
  security    16 MB
[INST.DISK  (FILESYSTEM OF DATA_DIRECTORY)]
  used  31 GB / 128 GB  (24%)
...
```

The lab used 2c4g VMs and four paced clients for 28 seconds. No disk filling, connection saturation, large lock storm, long soak, live wraparound or expiry fault was attempted. These paths remain not_run or L1/L2_only; system-account injection does not replace the separate S7 permission matrix.

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Connections exhausted/ordinary users cannot connect | Check limits and session sources, then use `kbdiag sessions` to find consumers |
| Standby is not receiving WAL | `kbdiag ha repl` to inspect receiver, state and last message |
| Disk space is low | `kbdiag space` to inspect filesystems for data, WAL and tablespaces |
| Database/replication summary looks unusual | Drill into `kbdiag ha` and `kbdiag wal` |
