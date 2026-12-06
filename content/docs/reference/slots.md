---
title: "slots: replication slots and retention"
linkTitle: "slots"
description: "List replication slots, active PIDs, retained WAL bytes, xmin/catalog_xmin blockers, and inactive slot warnings."
weight: 150
---

Reads `sys_replication_slots` and computes retained WAL from the current insert LSN (primary) or replay LSN (standby), or drills down into a single slot with `kbdiag slots <name>`. Read-only: never drops or modifies replication slots.

## Usage

```bash
kbdiag slots
kbdiag slots repmgr_slot_2          # single-slot L2 profile (plugin, xmin, wal_status)
kbdiag slots repmgr_slot_2 --json
```

## Key Options

| Option | Effect |
|---|---|
| `[name]` | Inspect one replication slot (`slot.detail`, including `plugin`, `database`, `temporary`, `confirmed_flush_lsn`, and `wal_status` when supported by server version) |
| `--json` | Emit structured JSON (`slot.list` and `slot.detail`) |

## Verdict & Reading Output

- **`WARN` (`exit=1`)**: `slot.inactive` when a replication slot is `active = false`, or `slot.wal_lost` with `wal_status = unreserved`. Output highlights retained WAL plus any `xmin` / `catalog_xmin` blockers (`kbdiag txn --xid <id>`).
- **`FAIL` (`exit=2`)**: `slot.wal_lost` when `wal_status = lost` (required WAL segments are already gone).
- **`OK` (`exit=0`)**: Active healthy slots (or no slots configured when listing all slots). On versions without `sys_replication_slots.wal_status` (e.g. KES V8R6), single-slot view shows an explicit version capability note rather than falsely triggering `UNKNOWN` or `Redacted`.
- **`UNKNOWN` (`exit=3`)**: Probe failure, timeout, or target slot not found (`slot.not_found`, `slot.detail.status="ok"`, `rows=[]`).

## Example (KES V9 Primary, `COLUMNS=80`)

```text
slots  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    2026-12-06T15:19:32Z)

SLOTS
-----
  count : 1
  row 1
    name        : repmgr_slot_2
    type        : physical
    active      : yes (pid 3977)
    retained    : 0 bytes
    xmin        : 146276
    xmin age    : 0
    restart_lsn : 10/53018B10
```

## Related Commands

- [`kbdiag wal`]({{< relref "/docs/reference/wal" >}}) — see WAL directory size alongside slot and archive retention
- [`kbdiag repl`]({{< relref "/docs/reference/repl" >}}) — check streaming replicas and standby receiver/replay status
- [`kbdiag vacuum`]({{< relref "/docs/reference/vacuum" >}}) / [`kbdiag txn`]({{< relref "/docs/reference/txn" >}}) — investigate dead tuples or long-running transactions holding `xmin`
