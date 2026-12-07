---
title: "repl: streaming replication and sync state"
linkTitle: "repl"
description: "Check synchronous standby settings, downstream replication lag, and standby upstream/replay progress."
weight: 140
aliases: ["/docs/reference/ha/"]
---

Reads `sys_stat_replication`, `synchronous_standby_names` / `synchronous_commit`, and standby receiver/replay views (`sys_stat_wal_receiver`, `sys_is_wal_replay_paused()`). Read-only: never modifies configuration or pauses/resumes replay; use `kbdiag cluster` for repmgr topology.

> Lag values are descriptive only. A standby replaying no new writes on an idle primary shows rising `last replayed transaction` age even with zero byte lag.

## Usage

```bash
kbdiag repl
kbdiag repl --json
```

## Key Options

| Option | Effect |
|---|---|
| `--json` | Emit structured JSON (`repl.sync`, `inst.upstream`, `repl.replay`, `repl.downstreams`) |

## Verdict & Reading Output

- **`WARN` (`exit=1`)**:
  - `inst.upstream`: standby has no WAL receiver or `last_msg_age_s` exceeds `wal_receiver_timeout`.
  - `repl.replay_paused`: `sys_is_wal_replay_paused()` is true on standby.
  - `repl.sync_short`: active `sync`/`quorum` candidates are fewer than `synchronous_standby_names` requires under `on`/`remote_write`/`remote_apply`.
- **`UNKNOWN` (`exit=3`)**: probe error/skip, unparsable `synchronous_standby_names`, or masked replication state (`REDACTED`).

## Example (KES V9 Standby, `COLUMNS=80`)

```text
repl  OK  (standby, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    2026-12-06T15:19:29Z)

UPSTREAM
--------
  status   : streaming
  upstream : 10.10.10.21:54321
  slot     : repmgr_slot_2
  last_msg : 11s ago

REPLAY
------
  received                  : 10/53016310
  replayed                  : 10/53016310  (caught up with what was received)
  last replayed transaction : 11s ago
  paused                    : no

DOWNSTREAMS
-----------
  count : 0
  No downstream replicas observed
```

## Related Commands

- [`kbdiag cluster`]({{< relref "/docs/reference/cluster" >}}) — repmgr node topology, primary visibility, and failover events
- [`kbdiag slots`]({{< relref "/docs/reference/slots" >}}) — inactive replication slots, WAL retention, and stale `xmin`
- [`kbdiag wal`]({{< relref "/docs/reference/wal" >}}) — WAL position, `sys_wal` size, and archive backlog
