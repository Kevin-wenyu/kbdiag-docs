---
title: "status"
description: "Check instance version, role, replication, activity, license, connections and local disk."
weight: 10
---

First command to run on an instance: one screen showing role, connection headroom, active/waiting sessions, license validity, replication lag and local data-directory disk usage.

## Usage

```bash
kbdiag status                                   # local Unix socket (includes disk)
kbdiag -h 10.10.10.22 -p 54321 -U system status # remote TCP connection
kbdiag status --json                            # JSON output
```

- `-h` specifies the host or socket directory; use `--help` for command help.
- Remote connections cannot read the target host's disk and report `[COVERAGE]` at the top so uninspected disk is never mistaken for healthy capacity.

## Example output

```text
status  OK  (KingbaseES V009R002C016, primary, oracle, system@local,
    endpoint=/tmp/.s.KINGBASE.54321, 2026-12-02T08:27:16Z)
[INSTANCE]
  uptime       2d 23h  (since 2026-11-29 09:11:19)
  data_dir     /data/kingbase/data  (port 54321)
  connections  2 / 97  (max 100, reserved 3)
  activity     0 active, 0 waiting, 0 idle-in-txn
  license      172d remaining
[REPLICATION]
  downstreams  1
  name   address      state      sync   replay_lag
  node2  10.10.10.22  streaming  async  0 bytes
[STORAGE]
  databases    5, total 26 GB  (largest: oneta_demo 26 GB)
  data_disk    31 GB / 128 GB used (24%), 97 GB free
```

- **Standbys** show upstream address, slot name, WAL replay state (`active`/`paused`) and replay lag under `[REPLICATION]`.
- **Non-monitoring users** who cannot read other sessions get exit code `3` (`UNKNOWN`) with `[REDACTED]` noting hidden fields.

## Alerts & next steps

| Condition | Level | Next step |
|---|---|---|
| Ordinary-user connections exhausted | `FAIL` | `kbdiag session` |
| Local data filesystem `>= 90%` / `>= 95%` | `WARN` / `FAIL` | `kbdiag space`, `kbdiag wal` |
| Standby receiver missing, disconnected or replay paused | `WARN` | `kbdiag repl` (standby), `kbdiag slots` (primary) |
| License `<= 30` days remaining / expired | `WARN` / `FAIL` | `kbdiag server license` |
