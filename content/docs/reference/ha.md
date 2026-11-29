---
title: "ha: high availability overview and replication"
description: "Inspect replication, slots and repmgr metadata, including the actual database connection."
weight: 185
---

> **Live evidence (2026-11-29)**: V8/V9 real S1–S6, S8 and S9 fault injection and controlled stress completed; S7 permissions/compatibility were separately verified read-only. Section 4 is node-specific: primary injections are not credited to standbys. Excerpts preserve actual PIDs/counters, with sensitive values sanitized; snapshot values are not fixed thresholds.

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

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S5: inactive slot WARN/1; single-active-primary/recovery-role cluster fallback OK/0 without repmgrd identity; slot dropped and HA restored. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; S5: real replay pause gives repl.replay_paused WARN/1; replay resumed and repl restored. No promotion, network partition or synchronous-failover injection. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S5: inactive slot WARN/1; single-active-primary/recovery-role cluster fallback OK/0 without repmgrd identity; slot dropped and HA restored. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; S5: real replay pause gives repl.replay_paused WARN/1; replay resumed and repl restored. No promotion, network partition or synchronous-failover injection. |


### 4.1 Real output examples and evidence scope

Sources are clean captures under local `/tmp/kbdiag-live-examples/v8/` and `v9/`, cross-checked with JSON and exit codes. Integrated code baseline: `ca116f2` (contains `a5ecce8` and `8ffcefb`). Excerpts select relevant sections; values are not invented and untested fault branches are not marked passed.

**V8 live excerpt** — `v8/s5-slots.txt`, code `a5ecce8`.

```text
[OVERVIEW]
  WARN | slots
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:34:38Z
[FINDINGS]
  WARN slot.inactive: replication slot kbdiag_w2_slot is inactive, retaining no WAL
[SLOTS]
  2
  name            type      active          retained  xmin  xmin age  restart_lsn
  kbdiag_w2_slot  physical  no              -         -     -         -
  repmgr_slot_2   physical  yes (pid 1793)  0 bytes   1674  0         0/9943728
```

**V9 live excerpt** — `v9/s5-slots.txt`, code `8ffcefb`.

```text
[OVERVIEW]
  WARN | slots
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:32:19Z
[FINDINGS]
  WARN slot.inactive: replication slot kbdiag_w2_slot is inactive, retaining no WAL
[SLOTS]
  2
  name            type      active          retained  xmin  xmin age  restart_lsn
  kbdiag_w2_slot  physical  no              -         -     -         -
  repmgr_slot_2   physical  yes (pid 2348)  0 bytes   1696  0         10/3B463F20
```

**V9 live excerpt** — `v9/s5-repl.txt`, code `8ffcefb`.

```text
[OVERVIEW]
  WARN | repl
  standby | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:32:20Z
[FINDINGS]
  WARN repl.replay_paused: WAL replay is paused on this standby (sys_wal_replay_pause()): queries still run, but it
    falls further behind, and a failover would first have to replay everything received
[UPSTREAM]
  status    streaming
  upstream  <lab-ip>:54321
  slot      repmgr_slot_2
  last_msg  7s ago
[REPLAY]
  received                   10/3B463F20
  replayed                   10/3B463F20  (caught up with what was received)
  last replayed transaction  9s ago
  paused                     yes
[DOWNSTREAMS]
  0
```

**V8 live excerpt** — `v8/s5-cluster.txt`, code `a5ecce8`.

```text
[IDENTIFICATION]
  local identification: recovery role=primary matched the single active primary in repmgr.nodes (fallback; no repmgrd
    ID/primary_slot_name match)
[NODES]
  2  (repmgr metadata in database esrep)
  id  name   type     upstream  active  priority  location  slot
  1   node1  primary  -         yes     100       default   repmgr_slot_1
  2   node2  standby  node1     yes     100       default   repmgr_slot_2
  this node is node1: repmgr says primary, the database is a primary
  attached here: node2
```

The lab used 2c4g VMs and four paced clients for 28 seconds. No disk filling, connection saturation, large lock storm, long soak, live wraparound or expiry fault was attempted. These paths remain not_run or L1/L2_only; system-account injection does not replace the separate S7 permission matrix.

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Standby is not streaming or last reply is stale | `kbdiag ha repl`; check receiver, LSN, lag and node logs |
| Too few sync candidates or degraded configuration | Verify attached standbys and `repmgrd`; do not assume role recovery completed |
| Slot retains WAL | `kbdiag ha slots`; identify slot/xmin and confirm its consumer state |
| repmgr metadata is missing | Verify `db=` and retry with `-d esrep` if appropriate |
