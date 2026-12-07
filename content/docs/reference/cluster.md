---
title: "cluster: repmgr cluster topology and sync mode"
linkTitle: "cluster"
description: "Inspect repmgr nodes, local role match, synchronous config, and recent cluster events (defaults to database esrep)."
weight: 160
---

Reads external repmgr metadata from database `esrep` by default, identifies the local node against KES recovery role, inspects local `repmgr.conf` synchronous settings, and lists recent events. Read-only: never promotes, rejoins, or contacts peer nodes over SSH.

## Usage

```bash
kbdiag cluster
kbdiag cluster --events-limit 0
kbdiag cluster --json
```

## Key Options

| Option | Effect |
|---|---|
| `-d <db>` | Query repmgr metadata in `<db>` instead of auto-selecting `esrep` |
| `--events-limit <n>` | Limit events shown in text output (`5` by default; `0` shows all collected) |
| `--json` | Emit structured JSON (`cluster.nodes`, `cluster.sync`, `cluster.events`, `inst.downstreams`) |

## Verdict & Reading Output

- **`WARN` (`exit=1`)**: `cluster.primaries` (multiple active primaries in repmgr metadata), `cluster.role_mismatch` (repmgr metadata disagrees with database recovery role), `cluster.inactive` (node marked inactive), `cluster.detached` (active repmgr standby not attached to this primary's `sys_stat_replication`), or `cluster.sync_degraded` (`repmgr.conf` requests synchronous mode while `synchronous_standby_names` is empty).
- **`UNKNOWN` (`exit=3`)**: Unresolved local node, insufficient privilege (`kbdiag_ro`), unreadable local `repmgr.conf` (or remote TCP connection), or failed downstream check. Narrow terminals switch `NODES` and `EVENTS` to compact cards automatically.
- **`OK` (`exit=0`)**: Single consistent topology and synchronous state match across collected metadata and kernel views, or `repmgr` metadata schema is absent (`not_applicable`).

## Example (KES V9 Primary, excerpt, `COLUMNS=80`)

```text
cluster  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, db=esrep,
    2026-12-06T15:19:33Z)

IDENTIFICATION
--------------
  local identification: repmgr.get_local_node_id()

NODES
-----
  count : 2  (repmgr metadata in database esrep)
  id  name   type     upstream  active  priority  location  slot
  --  -----  -------  --------  ------  --------  --------  -------------
  1   node1  primary  -         yes          100  default   repmgr_slot_1
  2   node2  standby  node1     yes          100  default   repmgr_slot_2
  this node is node1: repmgr says primary, the database is a primary
  attached here: node2

SYNCHRONOUS
-----------
  repmgr.conf               : async  (/data/kingbase/app/Server/bin/../etc/repmg
    r.conf)
  synchronous_standby_names : (empty: asynchronous)

EVENTS
------
  showing : 5 of 20 collected (latest first; --events-limit 0 shows all
    collected)
  row 1
    time    : 2026-12-06T15:19:18Z
    node    : node1
    event   : node_recovery_failed
    ok      : no
    details : node "node2" (ID: 2) auto-recovery failed
  row 2
    time    : 2026-12-06T15:19:18Z
    node    : node1
    event   : child_node_new_connect
    ok      : yes
    details : new standby "node2" (ID: 2) has connected
  ...
```

## Related Commands

- [`kbdiag repl`]({{< relref "/docs/reference/repl" >}}) — check kernel streaming replication links and replay lag
- [`kbdiag slots`]({{< relref "/docs/reference/slots" >}}) — inspect physical/logical slots backing cluster standbys
- [`kbdiag wal`]({{< relref "/docs/reference/wal" >}}) — check WAL retention and archive status
