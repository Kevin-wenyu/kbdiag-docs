---
title: "cluster: diagnostic field card"
description: "External repmgr topology in esrep by default; kernel replication remains a separate repl command."
weight: 160
---

> Historical evidence retains original command names, operation IDs, PIDs and counters. Old routes inside captures are not current recipes; use section 2. JSON operation IDs remain compatible. Renaming a page does not upgrade untested branches to passed.

## 1. When to run (scope & boundaries)

External repmgr topology in esrep by default; kernel replication remains a separate repl command.

## 2. Common recipes

```bash
kbdiag cluster
kbdiag -d esrep cluster
kbdiag cluster --json
```

## 3. SQL executed & production impact

Reads repmgr metadata and local identity. Verify the actual database in output; an explicit -d selects the metadata database. Metadata alone does not prove peer reachability or successful failover. No repair or promotion occurs.

## 4. Reading the output & dual-version validation matrix

Confirm the database shown in output first, then review local role, upstream/downstream states, synchronous candidate count, LSN gaps and slots. Lag is descriptive, without a universal failure threshold. `not_applicable` means a probe does not apply to this role, not that collection failed.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S5 single-active-primary / recovery-role fallback OK/0 without repmgrd identity; esrep metadata checked. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Prior cluster topology smoke retained; no standby topology fault, failover or network partition injection. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S5 single-active-primary / recovery-role fallback OK/0 without repmgrd identity; esrep metadata checked. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Prior cluster topology smoke retained; no standby topology fault, failover or network partition injection. |


### 4.1 Real captures

These are sanitized November 29 lab captures from baseline `ca116f2` (including `a5ecce8` and `8ffcefb`). Only this domain's captures are listed; another command or a primary injection is not credited to this node. Uncaptured branches remain not_run / L1/L2_only.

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

### Historical supplement: cluster

Captured on 2026-10-07 (UTC+08) on a local KingbaseES V008R006C009B0014 primary and standby, database `test`, using `~/kbdiag` built from Go source commit `d9121e7` (static linux/amd64 binary). This is lab evidence, not production validation. The cluster is managed by repmgr, with its metadata in database `esrep`. The WARN example was created by the fault-injection script that pauses the standby's WAL receiver (SIGSTOP) until the standby is no longer attached to the primary, the same one used on the [`slots`]({{< relref "/docs/reference/slots" >}}) page. Values belong to this capture only.

### Usage

```text
kbdiag cluster [--json]
```

No options of its own. Connection options are the same as for [`session`]({{< relref "/docs/reference/session" >}}), with one difference: without `-d`, `cluster` connects to database `esrep`, where repmgr keeps its metadata. kbdiag holds only one connection, so it does not open a second one for it. If there is no `esrep` database it falls back to the default database (not exit code 69, which only means the instance cannot be reached). It does not run the repmgr binaries, so the per-node `Status` column of `repmgr cluster show` (which connects to each node) is not available.

### Primary

```bash
~/kbdiag cluster
echo EXIT_CODE=$?
```

```text
cluster  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T21:32:29+08:00)

nodes: 2  (repmgr metadata in database esrep)
  id  name   type     upstream  active  priority  location  slot
  1   node1  primary  -         yes     100       default   repmgr_slot_1
  2   node2  standby  node1     yes     100       default   repmgr_slot_2
  this node is node1: repmgr says primary, the database is a primary
  attached here: node2

synchronous
  repmgr.conf                quorum  (/home/kingbase/cluster/install/kingbase/bin/../etc/repmgr.conf)
  synchronous_standby_names  ANY 1( node2)

events: 20  (the latest, at most 20)
  time                 node   event                  ok   details
  2026-10-07 20:54:40  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
  2026-10-07 20:54:34  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 20:52:33  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
  2026-10-07 20:52:27  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 20:51:57  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
  2026-10-07 20:51:51  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 20:37:30  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
  2026-10-07 20:37:24  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 20:36:53  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
  2026-10-07 20:36:47  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 17:23:02  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 43 seconds
  2026-10-07 17:23:01  node2  standby_recovery       yes  reconnected to local node "node2" (ID: 2), marking active
  2026-10-07 17:23:00  node1  node_recovery_success  yes  node "node2" (ID: 2) auto-recovery success
  2026-10-07 17:22:20  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 17:20:02  node2  standby_recovery       yes  reconnected to local node "node2" (ID: 2), marking active
  2026-10-07 17:20:01  node1  node_recovery_success  yes  node "node2" (ID: 2) auto-recovery success
  2026-10-07 17:20:01  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 43 seconds
  2026-10-07 17:19:18  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 17:12:14  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
  2026-10-07 17:12:08  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
EXIT_CODE=0
```

- `nodes` is repmgr's node table: type, upstream, active, priority, location and replication slot. The text marks which node this is, using repmgr's `get_local_node_id()` first and the `primary_slot_name` (`repmgr_slot_N`) otherwise. If it cannot tell which node it is, it does not compare roles and the verdict is not OK.
- The line `this node is node1: repmgr says primary, the database is a primary` is the comparison between repmgr's metadata and what the database itself says. `attached here: node2` is the standbys repmgr says follow this node that really have a walsender here.
- `events` is the latest 20 repmgr events. The disconnect and reconnect events in the list are from earlier test runs in this lab.
- A node that is up or not, and whether `repmgrd` is running, are not visible from one database; run `kbdiag status` on each node.
- The conninfo is not collected: it may contain a password.
- `synchronous` (primary only) puts what repmgr is configured to keep next to what the primary has now. The first line is `synchronous` from this node's repmgr.conf; kbdiag finds the file as `$sys_bindir/../etc/repmgr.conf` (the path repmgrd and kbha are started with, `sys_bindir` coming from repmgr's own table) and uses it only if its `node_id` and `data_directory` are this instance's. The second line is `synchronous_standby_names` now. kbdiag reads the file only when it runs on the database host (local socket, or loopback with the files there). Run remotely, or with the file unreadable, the section says why and the verdict on a primary is UNKNOWN, even if repmgr is set to `async`: kbdiag cannot tell what it is set to.

### Standby

```bash
~/kbdiag cluster
echo EXIT_CODE=$?
```

```text
cluster  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-10-07T17:21:03+08:00)

nodes: 2  (repmgr metadata in database esrep)
  id  name   type     upstream  active  priority  location  slot
  1   node1  primary  -         yes     100       default   repmgr_slot_1
  2   node2  standby  node1     yes     100       default   repmgr_slot_2
  this node is node2: repmgr says standby, the database is a standby

events: 20  (the latest, at most 20)
  time                 node   event                   ok   details
  2026-10-07 17:20:02  node2  standby_recovery        yes  reconnected to local node "node2" (ID: 2), marking active
  2026-10-07 17:20:01  node1  node_recovery_success   yes  node "node2" (ID: 2) auto-recovery success
  2026-10-07 17:20:01  node1  child_node_reconnect    yes  standby node "node2" (ID: 2) has reconnected after 43 seconds
  2026-10-07 17:19:18  node1  child_node_disconnect   yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 17:12:14  node1  child_node_reconnect    yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
  2026-10-07 17:12:08  node1  child_node_disconnect   yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 17:01:21  node2  standby_recovery        yes  reconnected to local node "node2" (ID: 2), marking active
  2026-10-07 17:01:21  node1  child_node_reconnect    yes  standby node "node2" (ID: 2) has reconnected after 43 seconds
  2026-10-07 17:01:19  node1  node_recovery_success   yes  node "node2" (ID: 2) auto-recovery success
  2026-10-07 17:00:38  node1  child_node_disconnect   yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 16:49:31  node1  child_node_new_connect  yes  new standby "node2" (ID: 2) has connected
  2026-10-07 16:49:28  node2  repmgrd_start           yes  monitoring connection to upstream node "node1" (ID: 1)
  2026-10-07 16:49:26  node1  node_recovery_success   yes  node "node2" (ID: 2) auto-recovery success
  2026-10-07 16:49:26  node2  node_rejoin             yes  node 2 is now attached to node 1
  2026-10-07 16:48:36  node1  repmgrd_start           yes  monitoring cluster primary "node1" (ID: 1)
  2026-09-29 20:06:21  node1  child_node_reconnect    yes  standby node "node2" (ID: 2) has reconnected after 8 seconds
  2026-09-29 20:06:13  node1  child_node_disconnect   yes  standby node "node2" (ID: 2) has disconnected
  2026-09-29 19:22:45  node1  child_node_reconnect    yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
  2026-09-29 19:22:38  node1  child_node_disconnect   yes  standby node "node2" (ID: 2) has disconnected
  2026-09-28 15:42:40  node1  child_node_reconnect    yes  standby node "node2" (ID: 2) has reconnected after 106 seconds
EXIT_CODE=0
```

The standby's repmgr metadata is replicated from the primary, so the node table and the events are the same. Only the comparison line is its own. `cluster.detached` is judged on the primary only.

### An explicit `-d`

```bash
~/kbdiag -d test cluster
echo EXIT_CODE=$?
```

```text
cluster  UNKNOWN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:21:11+08:00)

nodes: skipped  (no repmgr schema in database test named by -d; repmgr keeps it in database esrep by default)

events: skipped  (no repmgr schema in database test named by -d; repmgr keeps it in database esrep by default)
EXIT_CODE=3
```

When you give `-d` yourself, kbdiag trusts it. Database `test` has no repmgr schema, so both probes are `skipped`, which makes the verdict UNKNOWN (without `-d` the same absence would be `not_applicable`: not a repmgr cluster, or the metadata is somewhere else). The text says where repmgr keeps its data by default.

### A standby that is not attached

```bash
~/kbdiag cluster
echo EXIT_CODE=$?
```

```text
cluster  WARN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T21:33:04+08:00)

[WARN] cluster.detached  repmgr lists node2 as an active standby of this node (node1), but no walsender here has that application_name: it is not attached (repmgr cluster show would report it so), unless its conninfo sets another application_name
  verify: kbdiag status  # run on node2: is it up, is it receiving WAL
  verify: kbdiag slots  # whether its slot here is inactive

[WARN] cluster.sync_degraded  repmgr is configured for quorum replication (/home/kingbase/cluster/install/kingbase/bin/../etc/repmgr.conf), but synchronous_standby_names is empty: commits do not wait for any standby, so a failover now can lose committed transactions; repmgrd switched to asynchronous because node2 is not attached; it switches back when it returns
  verify: kbdiag repl  # which standbys stream and what synchronous_standby_names says

nodes: 2  (repmgr metadata in database esrep)
  id  name   type     upstream  active  priority  location  slot
  1   node1  primary  -         yes     100       default   repmgr_slot_1
  2   node2  standby  node1     yes     100       default   repmgr_slot_2
  this node is node1: repmgr says primary, the database is a primary
  not attached here: node2

synchronous
  repmgr.conf                quorum  (/home/kingbase/cluster/install/kingbase/bin/../etc/repmgr.conf)
  synchronous_standby_names  (empty: asynchronous)

events: 20  (the latest, at most 20)
  time                 node   event                  ok   details
  2026-10-07 21:33:03  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 20:54:40  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
  2026-10-07 20:54:34  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 20:52:33  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
  2026-10-07 20:52:27  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 20:51:57  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
  2026-10-07 20:51:51  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 20:37:30  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
  2026-10-07 20:37:24  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 20:36:53  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
  2026-10-07 20:36:47  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 17:23:02  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 43 seconds
  2026-10-07 17:23:01  node2  standby_recovery       yes  reconnected to local node "node2" (ID: 2), marking active
  2026-10-07 17:23:00  node1  node_recovery_success  yes  node "node2" (ID: 2) auto-recovery success
  2026-10-07 17:22:20  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 17:20:02  node2  standby_recovery       yes  reconnected to local node "node2" (ID: 2), marking active
  2026-10-07 17:20:01  node1  node_recovery_success  yes  node "node2" (ID: 2) auto-recovery success
  2026-10-07 17:20:01  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 43 seconds
  2026-10-07 17:19:18  node1  child_node_disconnect  yes  standby node "node2" (ID: 2) has disconnected
  2026-10-07 17:12:14  node1  child_node_reconnect   yes  standby node "node2" (ID: 2) has reconnected after 6 seconds
EXIT_CODE=1
```

- `cluster.detached` (WARN): repmgr still lists `node2` as an active standby of this node, but no walsender here has that application name, so it is not attached. repmgr would report it so too, unless the standby's conninfo sets another `application_name`. The text line `not attached here: node2` is the same fact.
- The newest event, `child_node_disconnect` at 21:33:03, is repmgr's own record of the same thing.
- It is a WARN: the business is not hit yet. Whether it is really down or only stuck shows only on the node itself, so the `verify` lines say to run `kbdiag status` on `node2` and `kbdiag slots` here.
- `cluster.sync_degraded` (WARN) is the consequence: repmgr.conf says `quorum`, but `synchronous_standby_names` is now empty (the `synchronous` section shows `(empty: asynchronous)`). repmgrd did that about 2 seconds after node2 went away and switches it back when node2 returns (the lab's hamgr.log shows the pair every time). Until then commits wait for no standby, so a failover would lose the transactions committed meanwhile. It is listed after `cluster.detached`, its cause.
- Ten seconds after the standby was let go again, the same command was OK and the list was back to `ANY 1( node2)`.
- The same finding with every standby attached means repmgrd has not switched back. It does within seconds of the standby returning, so a run in that moment can show it; if a second run still does, check that repmgrd is running on this node (the second `verify` line). That case is unit-tested only: producing it in the lab means stopping repmgrd.

### WARN findings not produced in the lab

Taken from the source, not captured. All are WARN, because repmgr acts on its metadata and a mismatch is a risk, but the business is not affected yet; whether it is a real split brain shows only on each node.

- `cluster.primaries`: repmgr lists more than one active primary. Its metadata says split brain; run `kbdiag status` on each to see which one is out of recovery.
- `cluster.inactive`: repmgr marks a node inactive, counted as failed or removed, so the cluster has one node less to fail over to.
- `cluster.role_mismatch`: repmgr says this node is a primary (or standby), but the database is the other.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | OK |
| 1 | WARN |
| 3 | UNKNOWN: data not collected or not visible |
| 64 | Usage error |
| 69 | Cannot connect |

[Back to the manual]({{< relref "/docs/reference" >}})

## 5. What to do next

Compare kbdiag repl on each node, then verify repmgrd and intended roles before intervention.
