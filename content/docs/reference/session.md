---
title: "session: overview and PID drill-down"
description: "Survey active sessions, then inspect one PID's SQL, waits, locks and execution progress."
weight: 20
---

> **Live evidence (2026-11-29)**: V8/V9 real S1–S6, S8 and S9 fault injection and controlled stress completed; S7 permissions/compatibility were separately verified read-only. Section 4 is node-specific: primary injections are not credited to standbys. Excerpts preserve actual PIDs/counters, with sensitive values sanitized; snapshot values are not fixed thresholds.

---

## 1. When to run (scope & boundaries)

After `sessions` or `lock` identifies a PID, use `session <pid>` for a snapshot of its identity, current/last SQL, waits, held/requested locks, and execution progress when available. It observes state; it does not cancel sessions or execute SQL.

Use `kbdiag waits` for wait distributions, `kbdiag progress` for operation phases, `kbdiag lock --tree` for lock chains, and `kbdiag txn` for the xmin horizon. Snapshots change, and a PID may end before collection.

---

## 2. Common recipes

```bash
kbdiag session
kbdiag session --wide
kbdiag session 12345
kbdiag session 12345 --json
kbdiag waits
kbdiag progress
```

`session` without a PID is the overview (alias `sessions`); `session <pid>` drills into one backend. `session waits` and `session progress` are instance-level views. Use global connection flags such as `--host`, `-p`, `-U` and `-d` for the target instance.

---

## 3. SQL executed & production impact

The command reads activity, lock and available progress views. It does not scan application tables or execute the session's SQL. The diagnostic connection is read-only and bounded by the command budget; privilege-masked fields must not be interpreted as empty values. `--debug` exposes SQL templates and collection metadata.

Waits and progress come from separate views. Progress appears only while a supported operation is running and a corresponding server row is available. Slow SQL never triggers an automatic `EXPLAIN`.

---

## 4. Reading the output & dual-version validation matrix

Check PID, user/database, state and statement first, then inspect waits, locks and progress phase. `idle in transaction` means the transaction remains open while the session is idle. Check locks to determine blocking and `txn` to investigate an old xmin horizon.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S1: holder/DDL detail and waits; lock findings WARN/1 while short session overview stays OK/0. S2 holder and S9 load observed. V8 active correlation explicitly unavailable: no activity queryid. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Prior session/waits/progress smoke retained; no standby blocker injection. S2 standby role behavior is verified by txn. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S1: holder/DDL detail and waits; lock findings WARN/1 while short session overview stays OK/0. S2 holder and S9 load observed. V9 negative queryid matched the live active PID. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Prior session/waits/progress smoke retained; no standby blocker injection. S2 standby role behavior is verified by txn. |


### 4.1 Real output examples and evidence scope

Sources are clean captures under local `/tmp/kbdiag-live-examples/v8/` and `v9/`, cross-checked with JSON and exit codes. Integrated code baseline: `ca116f2` (contains `a5ecce8` and `8ffcefb`). Excerpts select relevant sections; values are not invented and untested fault branches are not marked passed.

**V8 live excerpt** — `v8/s1-holder.txt`, code `a5ecce8`.

```text
session  WARN  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, 2026-11-29T15:34:07Z)

[WARN] lock.waiting  session 28438 has waited 17s for AccessExclusiveLock on kb_s1.blocked, blocked by 28415

[SESSION 28415]
  user         system
  database     test
  application  kbdiag_s1_A
  client       local
  type         client backend
  backend      17s
  state        idle in transaction  (for 17s)
  xact         17s
  query        17s
  wait         -
  xid / xmin   1661 / -

[LAST SQL]
  UPDATE kb_s1.blocked SET v=v+1 WHERE id=1;

[BLOCKING (1)]
  PID 28438 | APP kbdiag_s1_B | kb_s1.blocked | AccessExclusiveLock | waited 17s
    > system/test | ALTER TABLE kb_s1.blocked ADD COLUMN extra int;

[HOLDS (2)]
  object              mode
  kb_s1.blocked       RowExclusiveLock
  kb_s1.blocked_pkey  RowExclusiveLock
```

**V9 live excerpt** — `v9/s6-live-session.txt`, code `8ffcefb`.

```text
session  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, 2026-11-29T15:35:44Z)

[SESSION 35128]
  user         system
  database     test
  application  kbdiag_s1_sql
  client       local
  type         client backend
  backend      8s
  state        active  (for 8s)
  xact         8s
  query        8s
  wait         Timeout:SysSleep
  xid / xmin   - / 2197
  queryid  -7832994552598117597

[SQL]
  select pg_sleep(90), 123456789;

[NEXT]
  kbdiag locks  # global blocking picture
  kbdiag txn  # transaction horizon and prepared transactions
```

The lab used 2c4g VMs and four paced clients for 28 seconds. No disk filling, connection saturation, large lock storm, long soak, live wraparound or expiry fault was attempted. These paths remain not_run or L1/L2_only; system-account injection does not replace the separate S7 permission matrix.

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Session waits for a lock | `kbdiag lock --tree` to inspect the full blocking chain |
| Waits cluster around an event | `kbdiag waits` to inspect the distribution |
| Operation reports a phase | `kbdiag progress` to inspect phase and remaining work |
| Long transaction or old xmin | `kbdiag txn` to inspect active and prepared transactions |
