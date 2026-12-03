---
title: "cluster: repmgr cluster topology and sync mode"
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

- **`FAIL` (`exit=2`)**: `cluster.split_brain` (multiple active primaries) or `cluster.role_mismatch` when repmgr and kernel disagree cleanly.
- **`WARN` (`exit=1`)**: `cluster.follower_detached`, `cluster.node_inactive`, or `cluster.sync_degraded` (`repmgr.conf` sets `sync`/`quorum`/`all` while `synchronous_standby_names` is empty or invalid).
- **`UNKNOWN` (`exit=3`)**: Missing `repmgr` schema (e.g. non-`esrep` database), insufficient privilege (`kbdiag_ro`), or unreadable local `repmgr.conf`. Narrow terminals switch `[NODES]` and `[EVENTS]` to compact cards automatically.

## Example (KES V9 Primary, `COLUMNS=80`)

```text
cluster  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, db=esrep,
    2026-12-03T03:48:08Z)
[IDENTIFICATION]
  local identification: recovery role=primary matched the single active primary
    in repmgr.nodes (fallback; no repmgrd ID/primary_slot_name match)
[NODES]
  2  (repmgr metadata in database esrep)
  id  name   type     upstream  active  priority  location  slot
  1   node1  primary  -         yes     100       default   repmgr_slot_1
  2   node2  standby  node1     yes     100       default   repmgr_slot_2
  this node is node1: repmgr says primary, the database is a primary
  attached here: node2
[SYNCHRONOUS]
  repmgr.conf                async  (/data/kingbase/app/Server/bin/../etc/repmgr
    .conf)
  synchronous_standby_names  (empty: asynchronous)
[EVENTS]
  showing 3 of 20 collected (latest first; --events-limit 0 shows all collected)
  2026-11-28T00:04:35Z  node1  child_node_reconnect  ok=yes
    standby node "node2" (ID: 2) has reconnected after 1384 seconds
```

## Related Commands

- `kbdiag repl` — check kernel streaming replication links and replay lag
- `kbdiag slots` — inspect physical/logical slots backing cluster standbys
- `kbdiag wal` — check WAL retention and archive status
