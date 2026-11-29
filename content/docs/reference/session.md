---
title: "session: session drill-down"
description: "Inspect one PID's SQL, wait events, locks and execution progress."
weight: 20
---

> **Evidence baseline**: Command smoke tests ran on barn KES V8/V9 primaries and standbys; section 4 lists exact builds, tested paths and untested branches. Only listed paths are marked `passed`; untested scenarios remain `L1/L2_only` or `not_applicable`.

---

## 1. When to run (scope & boundaries)

After `sessions` or `lock` identifies a PID, use `session <pid>` for a snapshot of its identity, current/last SQL, waits, held/requested locks, and execution progress when available. It observes state; it does not cancel sessions or execute SQL.

Use `kbdiag waits` for wait distributions, `kbdiag progress` for operation phases, `kbdiag lock --tree` for lock chains, and `kbdiag txn` for the xmin horizon. Snapshots change, and a PID may end before collection.

---

## 2. Common recipes

```bash
kbdiag session 12345
kbdiag session 12345 --json
kbdiag waits
kbdiag progress
```

`session` requires a PID; the other commands show instance-level views. Use global connection flags such as `-h`, `-p`, `-U` and `-d` for the target instance.

---

## 3. SQL executed & production impact

The command reads activity, lock and available progress views. It does not scan application tables or execute the session's SQL. The diagnostic connection is read-only and bounded by the command budget; privilege-masked fields must not be interpreted as empty values. `--debug` exposes SQL templates and collection metadata.

Waits and progress come from separate views. Progress appears only while a supported operation is running and a corresponding server row is available. Slow SQL never triggers an automatic `EXPLAIN`.

---

## 4. Reading the output & dual-version validation matrix

Check PID, user/database, state and statement first, then inspect waits, locks and progress phase. `idle in transaction` means the transaction remains open while the session is idle. Check locks to determine blocking and `txn` to investigate an old xmin horizon.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; Live `session`, `session waits` and `session progress` passed (exit 0). Privilege spot-check: `system` is a `sys_monitor` member with no redactions; `kbdiag_ro` is not a member and receives masked session fields. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Live `session`, `session waits` and `session progress` passed (exit 0); no special blocker scenario was injected (`L1/L2_only`). |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; Live `session`, `session waits` and `session progress` passed (exit 0). Privilege spot-check: `system` is a `sys_monitor` member with no redactions; `kbdiag_ro` is not a member and receives masked session fields. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Live `session`, `session waits` and `session progress` passed (exit 0); no special blocker scenario was injected (`L1/L2_only`). |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Session waits for a lock | `kbdiag lock --tree` to inspect the full blocking chain |
| Waits cluster around an event | `kbdiag waits` to inspect the distribution |
| Operation reports a phase | `kbdiag progress` to inspect phase and remaining work |
| Long transaction or old xmin | `kbdiag txn` to inspect active and prepared transactions |
