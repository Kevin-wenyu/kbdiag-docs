---
title: "ha: high availability overview and replication"
description: "Inspect replication, slots and repmgr metadata, including the actual database connection."
weight: 185
---

> **Evidence baseline**: 2.0 behavior follows code and L1/L2 tests. KES V8/V9 barn live acceptance is pending; status remains **L1/L2_only**.

---

## 1. When to run (scope & boundaries)

`kbdiag ha` summarizes high availability. `ha repl` inspects replication and lag, `ha slots` inspects replication slots, and `ha cluster` reviews repmgr nodes/events against the database's role. Each command connects to one database; it cannot prove that other nodes are reachable.

`ha cluster` prefers `esrep` by default, and output identifies the database actually used. If repmgrd is not running and the primary is in synchronous degradation, recovery-role fallback is guarded: verify the observed state and intended role. A check is not an automatic failover or repair.

---

## 2. Common recipes

```bash
kbdiag ha
kbdiag ha repl
kbdiag ha slots
kbdiag ha cluster
kbdiag -d esrep ha cluster
```

Use `-d` when repmgr metadata lives in another database. Without it, verify the selected connection database and the reported `db=`; do not assume it always connected to `esrep`.

---

## 3. SQL executed & production impact

Subcommands read replication views, replication slots and repmgr metadata. Probes depend on primary/standby role; role-inapplicable data is marked `not_applicable`. A connection to one database cannot establish reachability from this host to every node.

Cluster sync diagnostics compare local repmgr configuration with `synchronous_standby_names` and node state. When repmgrd is not running, kbdiag prompts an operator to verify the service and recovery role; it does not claim recovery or promote a standby automatically.

---

## 4. Reading the output & dual-version validation matrix

Confirm the database shown in output first, then review local role, upstream/downstream states, synchronous candidate count, LSN gaps and slots. Lag is descriptive, without a universal failure threshold. `not_applicable` means a probe does not apply to this role, not that collection failed.

| Environment | Validation | Notes |
|---|---|---|
| KES V8 | `L1/L2_only` | Barn live acceptance pending |
| KES V9 | `L1/L2_only` | Barn live acceptance pending |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Standby is not streaming or last reply is stale | `kbdiag ha repl`; check receiver, LSN, lag and node logs |
| Too few sync candidates or degraded configuration | Verify attached standbys and `repmgrd`; do not assume role recovery completed |
| Slot retains WAL | `kbdiag ha slots`; identify slot/xmin and confirm its consumer state |
| repmgr metadata is missing | Verify `db=` and retry with `-d esrep` if appropriate |
