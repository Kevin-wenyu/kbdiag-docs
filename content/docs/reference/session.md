---
title: "session"
description: "List active and blocking sessions, inspect one PID's SQL and locks, or group current wait events."
weight: 30
aliases: ["/docs/reference/sessions/", "/docs/reference/waits/"]
---

Inspect live instance sessions from three angles: `session` (overview and blocking/active list), `session <pid>` (one session's SQL, waits and locks), and `session waits` (wait-event distribution).

## Usage

```bash
kbdiag session                          # overview + active, in-txn and blocking sessions
kbdiag session --app order-svc          # filter by app (still excludes ordinary idle)
kbdiag session --all --wide             # include idle/background sessions and client:port/queryid
kbdiag session 91166                    # inspect one PID (SQL, waits, locks held/blocked)
kbdiag session waits                    # group active/waiting sessions by wait event
```

- Identity filters (`--app`, `--session-user`, `--session-db`) only narrow the displayed table; `[OVERVIEW]` and JSON remain instance-wide. Add `--state idle` or `--all` to include ordinary idle sessions.
- Common dynamic flags: `--state active|idle|idle-in-txn|waiting`, `--wait-type Lock|IO|...`, `--min-xact-age <sec>`, `--sort xact|query`, `--limit <N>`.

## Example output

```text
sessions  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    2026-12-02T14:29:41Z)

[OVERVIEW]
  connected   : 3 client sessions (not counting kbdiag), 7 background
  states      : active=2, idle-in-txn=1
  wait events : Client=1, Lock=1, Timeout=1 (excl. idle Client/Activity)
  blocking    : 1 direct blocker -> 1 waiting session
                (sessions verdict judges idle-in-txn only)

[BLOCKING FOCUS]
  PID 91166  kbdiag_day2_holder idle in txn    (2s) -> blocking 1 (91169)

[ACTIVE & IN-TXN SESSIONS (3)]
  PID    STATE        XACT  QUERY  WAIT                BLOCK
  91166  idle in txn  2s    2s     Client:ClientRead   blocking 1
    > system/test (kbdiag_day2_holder) | UPDATE public.kb_sess_day2 SET val=...
  91169  active       2s    2s     Lock:transactionid  by 91166
    > system/test (kbdiag_day2_waiter) | UPDATE public.kb_sess_day2 SET val=...
```

- **`session <pid>`** prints the full SQL (or `[LAST SQL]` when idle in transaction), `[WAITING FOR]`, `[BLOCKING]` and `[HOLDS]` locks, plus direct upstream `kbdiag session <blocker_pid>` next steps.
- **`session waits`** separates idle `walsender` / background loops from active waits; non-monitoring users get exit code `3` (`UNKNOWN`) with `[REDACTED]` and visible counts instead of fake `0` activity.

## Alerts & next steps

| Signal | Level | Next step |
|---|---|---|
| `idle in transaction` `>= 300s` (`--idle-in-txn-warn`) | `WARN` | `kbdiag session <pid>` |
| Direct lock blocking (`[BLOCKING FOCUS]`) | Info / `WARN` on detail | `kbdiag lock --tree`, `kbdiag session <blocker_pid>` |
| Lock wait `>= 10s` in `session <pid>` (`--lock-wait-warn`) | `WARN` | `kbdiag lock --tree`, `kbdiag txn` |
