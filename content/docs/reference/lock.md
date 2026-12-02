---
title: "lock"
description: "Inspect lock waits, blocker trees, and DDL queue predecessors."
weight: 40
aliases: ["/docs/reference/locks/"]
---

Find who holds locks, who is waiting in the queue, and whether a blocked DDL request is stalling downstream reads or writes.

## Usage

```bash
kbdiag lock                             # active blockers and waiters summary
kbdiag lock --tree                      # blocking hierarchy + DDL queue predecessors
kbdiag lock 91815                       # focus on the chain connected to PID 91815
kbdiag lock --table public.orders       # focus on chains touching one table
kbdiag lock --tree --limit 100          # raise waiter display cap (--limit 0 for all)
```

- `--lock-wait-warn <sec>` sets the wait threshold for `WARN` (default `10`).
- With `lock <pid>` or `--table`, `[GLOBAL FINDINGS]` summarizes the whole instance while `[BLOCKERS]`, `[WAITING]`, and `[NEXT]` stay focused on that chain.

## Example output

```text
locks  WARN  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, db=test,
    2026-12-02T14:56:23Z)

[WARN] lock.waiting  session 91817 has waited 2s for AccessExclusiveLock on
  public.kb_lock_day3, blocked by 91815

[WARN] lock.waiting  session 91819 has waited 2s for AccessShareLock on
  public.kb_lock_day3, blocked by 91817

[OVERVIEW]
  waiting : 2 sessions, 2 lock requests

[BLOCKING TREE]
  +- PID 91815 [root holder]
     > public.kb_lock_day3 RowShareLock
     > user=system app=kbdiag_lock_holder
     > SQL: SELECT * FROM public.kb_lock_day3 WHERE id=1 FOR UPDATE;
  | +- PID 91817 [DDL queue predecessor]
        > queued ahead for public.kb_lock_day3 AccessExclusiveLock
        > user=system app=kbdiag_lock_ddl
        > SQL: ALTER TABLE public.kb_lock_day3 ADD COLUMN extra int;
  | | +- PID 91819

[WAITING]
  +- PID 91817 | waited 2s | by 91815
     > AccessExclusiveLock | public.kb_lock_day3
  +- PID 91819 | waited 2s | by 91817
     > AccessShareLock | public.kb_lock_day3
     > user=system app=kbdiag_lock_reader
     > SQL: SELECT * FROM public.kb_lock_day3;

[NEXT]
  - inspect blocker: kbdiag session 91815
  - inspect blocker: kbdiag session 91817
```

- **`[root holder]` / `[DDL queue predecessor]`**: highlights the top unblocked session and any waiting `AccessExclusiveLock` blocking subsequent requests behind it.
- **Estimated waits on V8**: on versions without `sys_locks.waitstart`, waits appear as `<=Ns (est.)` derived from `state_change` (upper bound). Non-monitoring users see `UNKNOWN` (`exit 3`) when wait times are redacted.

## Alerts & next steps

| Condition | Level | Next step |
|---|---|---|
| Lock wait `>= 10s` (`--lock-wait-warn`) | `WARN` | `kbdiag session <root_pid>`, `kbdiag lock --tree` |
| Blocked by a prepared transaction (`2PC`) | `WARN` | `kbdiag txn` |
| Partial blocker lookup (`>50` waiting PIDs) | Info | Narrow scope with `kbdiag lock <pid>` or `--table <table>` |
