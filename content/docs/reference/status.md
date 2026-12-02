---
title: "status: first-glance instance overview"
description: "Quickly inspect role, mode, replication, activity, license, connections, database summary and local disk."
weight: 10
---

> Historical evidence retains original command names, operation IDs, PIDs and counters. Old routes inside captures are not current recipes; use section 2. JSON operation IDs remain compatible. Renaming a page does not upgrade untested branches to passed.

## 1. When to run (scope & boundaries)

Run `kbdiag status` after connecting to get a single-screen operational overview: full version, `database_mode`, primary/standby role, uptime, ordinary-user connection headroom, session activity summary (`active` / `waiting` / `idle-in-txn`, excluding background `Activity` loops), license validity, replication status/lag, database total summary and local data-directory disk. It is a first-glance triage entry, not a lock tree, transaction or per-database storage breakdown.

Health checks in `status` cover:
- **Connections (`inst.connections`)**: ordinary users can no longer connect → `FAIL`
- **Replication (`inst.upstream`, `repl.replay`)**: standby has no WAL receiver, receiver not streaming, last message older than `wal_receiver_timeout`, or WAL replay paused → `WARN` (on primary, `inst.upstream` and `repl.replay` are `not_applicable`)
- **Local disk (`inst.disk`)**: data-directory filesystem usage `>= 90%` → `WARN`, `>= 95%` → `FAIL`; on a remote connection local disk is `not_applicable` and explicitly flagged in `[COVERAGE]` as uninspected
- **License (`license.info`)**: `<= 30` days remaining → `WARN` (`license.expiring`), expired → `FAIL` (`license.expired`)
- **Session visibility (`wait.summary`)**: privilege-masked rows trigger `[REDACTED]` and `UNKNOWN` (never fake `OK`)

## 2. Common recipes

```bash
kbdiag status
kbdiag status --json
kbdiag -h 10.10.10.22 -p 54321 -U system status
kbdiag status --help
```

`-h` is the shorthand for `--host` (matching `ksql`/`psql`); use `--help` for command help. A local Unix socket can inspect host disk; a remote TCP or loopback connection reports `data_disk: unavailable (remote connection)` under `[COVERAGE]` so uninspected disk is never mistaken for healthy capacity.

## 3. SQL executed & production impact

Reads instance identity (`inst.info`), database total/largest size (`inst.databases`), replication streams and lag (`repl.downstreams` / `inst.upstream` / `repl.replay`), license validity (`license.info`), grouped session wait summary (`wait.summary`), and local `statfs` when connected over Unix socket. Collection is read-only over a single connection with `lock_timeout`; it never scans application tables, runs `EXPLAIN`, or mutates cluster state.

## 4. Reading the output & dual-version validation matrix

Confirm the header (`version`, `role`, `database_mode`, `user@location`, `endpoint`) and any `[COVERAGE]`, `[REDACTED]` or `[FINDINGS]` blocks at the top first, then scan `[INSTANCE]`, `[REPLICATION]` and `[STORAGE]`. Full database lists belong in `kbdiag space`.

| Node / Scenario | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014` (`a73abfd`): 80-column `[INSTANCE]` / `[REPLICATION]` / `[STORAGE]`, `oracle` mode, `82d remaining`, `replay_lag`, `0 active` idle check |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014` (`a73abfd`): local `OK/0` with `upstream`/`replay`, `0 active` idle check |
| KES V9 primary (`system` & `kbdiag_ro`) | `passed` | `KingbaseES V009R002C016` (`a73abfd`): `system` `OK/0` (background `WalSenderMain` excluded); `kbdiag_ro` exit `3` (`UNKNOWN`) with `[REDACTED]` for `wait.summary.*` |
| KES V9 standby (local & `-h` remote) | `passed` | `KingbaseES V009R002C016` (`a73abfd`): local `OK/0` with `upstream`/`replay`; remote via `-h 10.10.10.22 -p 54321` surfaces `[COVERAGE] inst.disk: not_applicable (...; local disk was not inspected)` |
| Disk `>=90%/95%`, license expiry, replay pause, connection exhaustion | `L1/L2_only` | Covered by unit/scenario tests (`TestStatusDiskThresholds`, `TestStatusVitalSignals`); not fault-injected on 2c4g VMs |

### 4.1 Real output examples and evidence scope

All excerpts below are exact 80-column live captures from commit `a73abfd` (`go vet ./... && go test ./...`: 1021 passed across 8 packages).

**V8 primary (local Unix socket)** — `kes8-node1`, `system`:

```text
status  OK  (KingbaseES V008R006C009B0014, primary, oracle, system@local,
    endpoint=/tmp/.s.KINGBASE.54321, 2026-12-02T08:46:49Z)
[INSTANCE]
  uptime       2d 23h  (since 2026-11-29 09:11:14)
  data_dir     /data/kingbase/data  (port 54321)
  connections  1 / 97  (max 100, reserved 3)
  activity     0 active, 0 waiting, 0 idle-in-txn
  license      82d remaining
[REPLICATION]
  downstreams  1
  name   address      state      sync   replay_lag
  node2  10.10.10.12  streaming  async  0 bytes
[STORAGE]
  databases    4, total 60 MB  (largest: test 16 MB)
  data_disk    7744 MB / 128 GB used (6%), 120 GB free
```

**V9 standby (remote via `-h`)** — `kes9-node1` -> `10.10.10.22:54321`, `system`:

```text
status  OK  (KingbaseES V009R002C016, standby, oracle, system@remote,
    endpoint=10.10.10.22:54321, 2026-12-02T08:46:49Z)
[COVERAGE]
  inst.disk: not_applicable (remote connection; local disk was not inspected)
[INSTANCE]
  uptime       2d 23h  (since 2026-11-29 09:11:24)
  data_dir     /data/kingbase/data  (port 54321)
  connections  1 / 97  (max 100, reserved 3)
  activity     0 active, 0 waiting, 0 idle-in-txn
  license      172d remaining
[REPLICATION]
  upstream     streaming from 10.10.10.21:54321 (slot repmgr_slot_2, msg 22s
    ago)
  replay       active, lag 0 bytes
  downstreams  0
[STORAGE]
  databases    5, total 26 GB  (largest: oneta_demo 26 GB)
  data_disk    unavailable (remote connection)
```

## 5. What to do next

| Signal | Next step |
|---|---|
| Connections exhausted / high `activity` | Run `kbdiag session` to see consumers, blockers and wait states |
| Standby receiver missing, stuck or replay paused | Run `kbdiag repl` on the standby and `kbdiag slots` on the primary |
| Disk space is low (`>= 90%`) | Run `kbdiag space` and `kbdiag wal` to inspect disk, WAL and tablespaces |
| License expiring (`<= 30d`) or expired | Run `kbdiag server license` for full license metadata |
