---
title: "session: overview and PID drill-down"
description: "Survey active sessions, then inspect one PID's SQL, waits, locks and execution progress."
weight: 30
aliases: ["/docs/reference/sessions/", "/docs/reference/waits/"]
---

> Historical evidence retains original command names, operation IDs, PIDs and counters. Old routes inside captures are not current recipes; use section 2. JSON operation IDs remain compatible. Renaming a page does not upgrade untested branches to passed.

## 1. When to run (scope & boundaries)

After `session` or `lock` identifies a PID, use `session <pid>` for a snapshot of its identity, current/last SQL, waits, held/requested locks, and execution progress when available. It observes state; it does not cancel sessions or execute SQL.

Use `kbdiag session waits` for wait distributions, `kbdiag progress` for operation phases, `kbdiag lock --tree` for lock chains, and `kbdiag txn` for the xmin horizon. Snapshots change, and a PID may end before collection.

## 2. Common recipes

```bash
kbdiag session
kbdiag session --wide
kbdiag session 12345
kbdiag session 12345 --json
kbdiag session waits
kbdiag progress
```

`session` without a PID is the overview (hidden compatibility alias `sessions`); `session <pid>` drills into one backend. `session waits` and `progress` are separate instance-level views. Use global connection flags such as `--host`, `-p`, `-U` and `-d` for the target instance.

## 3. SQL executed & production impact

The command reads activity, lock and available progress views. It does not scan application tables or execute the session's SQL. The diagnostic connection is read-only and bounded by the command budget; privilege-masked fields must not be interpreted as empty values. `--debug` exposes SQL templates and collection metadata.

Waits and progress come from separate views. Progress appears only while a supported operation is running and a corresponding server row is available. Slow SQL never triggers an automatic `EXPLAIN`.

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

### Historical supplement: sessions

> **Evidence baseline**: Captured on 2026-11-29 in the local `barn` dual-version lab (`kes8-node1`: `KingbaseES V008R006C009B0014`, `kes9-node1`: `KingbaseES V009R002C016`, `aarch64`, `database_mode=oracle`). Lab evidence does not replace production acceptance; `demo-*` sessions were generated by a low-load simulation script.

---

### 1. When to run (scope & boundaries)

Run `kbdiag session` right after `status` to triage instance activity and pinpoint suspect PIDs in seconds:

- **Questions it answers**:
  1. Who holds the connections (top 10 `user / database / application / client` groups with `active` and `idle_in_txn` counts)?
  2. What is the mutually exclusive client state breakdown (`active` / `idle` / `idle in transaction` / `aborted` / `hidden`) and non-idle wait-event distribution (`Lock` / `IO` / `LWLock` / `Timeout` / `Client`)?
  3. Which sessions are long-running, leaking `idle in transaction` (`WARN` past threshold), or directly blocking others (`blocking N`)?
- **Out of scope**:
  - Multi-level lock trees and lock modes → `kbdiag lock`
  - One session's full retained SQL, locks held, and wait details → `kbdiag session <pid>`
  - Oldest `xmin` vacuum horizon and 2PC transactions → `kbdiag txn`
  - **`OK` boundary**: `session` only judges the `session.idle_in_txn` rule (default ≥ 300s `WARN`). When lock blocking exists, a footer `hint` points to `kbdiag lock` and `kbdiag session <pid>`; do not read `OK` as "no lock waits".

---

### 2. Common recipes

```bash
# 1. Default compact view: state/wait/top-10 summaries + non-idle & blocking client sessions (sorted by xact age)
kbdiag session

# 2. Find long-running active SQL (sorted by current/last statement start age)
kbdiag session --state active --sort query

# 3. Filter strictly to lock waiters (exact wait_event_type match)
kbdiag session --wait-type Lock

# 4. Narrow by business application or database
kbdiag session --app demo-lock-holder
kbdiag session --session-db kingbase --sql-len 0

# 5. Inspect idle-in-transaction leaks with a lower WARN threshold
kbdiag session --state idle-in-txn --idle-in-txn-warn 10

# 6. Wide view (client:port, backend age, V9 queryid) + inspect executed SQL
kbdiag session --wide --debug

# 7. Machine-readable JSON (display filters/sort are text-only; JSON is unfiltered, bounded only by --limit)
kbdiag session --json --limit 0
```

| Flag | Scope | Description |
|---|---|---|
| `--all` | text-only | List every session, including `idle` clients and background processes |
| `--wide` | text-only | Add `client:port`, `backend` age, and V9 `queryid` columns |
| `--sort xact\|query` | text-only | Sort by transaction age (default `xact`) or current/last statement start age (`query`), NULLs last, tie-broken by PID |
| `--session-user U` / `--session-db D` / `--app A` | text-only | Filter displayed rows by user, database, or exact `application_name` (distinct from connection flags `-U`/`-d`) |
| `--state S` | text-only | Filter by `active`, `idle`, `idle-in-txn` (includes `aborted`), or `waiting` (any non-idle wait event) |
| `--wait-type T` | text-only | Case-insensitive filter on `wait_event_type` (e.g. `Lock`, `IO`, `LWLock`) |
| `--min-xact-age S` | text-only | Show sessions with transaction age ≥ S seconds (`aborted` sessions have NULL `xact` age) |
| `--sql-len N` | text-only | Max SQL display width: defaults to **auto-fit terminal width** (`TIOCGWINSZ`/`COLUMNS`, 120 for non-TTY); `0` unlimited (still capped by `track_activity_query_size`) |
| `--limit N` | text + JSON | Cap displayed/JSON rows, default `50`, `0` for all (rejects negative values) |
| `--idle-in-txn-warn S` | rule | WARN threshold in seconds for `idle in transaction`, default `300` (rejects `NaN`/`Inf`/negative) |
| `--debug` / `--json` / `--total-timeout` | global | `--debug` logs `probe_id`/`variant`/`hash`/SQL/timing/remaining budget to stderr; `--json` warns on stderr if combined with text-only filters |

---

### 3. SQL executed & production impact

Run `kbdiag session --debug` to verify the exact SQL variant and hash executed by the binary:

- **Base activity probe (`probe=session.activity`)**:
  - V8 variant: `variant=v8-base` · `hash=949340f798a1` (`null::text as queryid`)
  - V9 variant: `variant=v9-queryid` · `hash=8944e6cd6432` (auto-selected when `sys_stat_activity.queryid` exists)

```sql
select pid,
       usename::text,
       datname::text,
       application_name,
       host(client_addr),
       backend_type,
       state,
       backend_xid::text,
       backend_xmin::text,
       round(extract(epoch from now() - xact_start)::numeric, 1)::float8 as xact_age_s,
       round(extract(epoch from now() - query_start)::numeric, 1)::float8 as query_age_s,
       round(extract(epoch from now() - state_change)::numeric, 1)::float8 as state_age_s,
       wait_event_type,
       wait_event,
       query,
       client_port,
       round(extract(epoch from now() - backend_start)::numeric, 1)::float8 as backend_age_s,
       queryid::text as queryid   -- V8 variant uses null::text as queryid
from sys_stat_activity
where pid <> sys_backend_pid()
order by xact_age_s desc nulls last, pid
```

- **Bounded on-demand blocker lookup (`probe=session.blockers` · `variant=bounded-lock-pids`)**:
  - Executed **only** when visible sessions have `wait_event_type = 'Lock'`, capped at **50 distinct lock-waiting PIDs** (0 extra queries when no lock waits exist; degrades gracefully with `partial` note or `?` if capped or unprivileged):

```sql
select p, sys_blocking_pids(p)
from unnest($1::int[]) as p
```

- **Production impact (Tier 0 low-interference)**:
  - Single read-only connection (`default_transaction_read_only = on`, `lock_timeout = 500ms`, `30s` total command deadline with SIGINT/SIGTERM cancellation).
  - Reads in-memory `sys_stat_activity` only—**no table scans, no relation locks** (~20–30ms in lab runs).
  - **Standby**: works normally.
  - **Privileges**: superuser or `sys_monitor` sees all sessions; unprivileged accounts record masked columns in `redacted[]`, render `block` as `?`, and yield `UNKNOWN` when no findings fire.

---

### 4. Reading the output & verification matrix

#### Live sample (`kes8-node1`, 13 simulated sessions, pure-ASCII hierarchical layout + adaptive width)

```text
sessions  WARN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-11-29T12:44:19Z)

[WARN] session.idle_in_txn  session 9025 has been idle in transaction for 839s
  verify: kbdiag session 9025  # which locks it holds, whether it blocks anyone

[OVERVIEW]
  connected   : 13 client sessions (not counting kbdiag), 1 walsender, 5 background
  states      : active=4, idle-in-txn=2, aborted=1, idle=6
  wait events : Client=3, Lock=2, Timeout=2 (excl. idle Client/Activity)

[BLOCKING FOCUS]
  PID 9028   demo-lock-holder   idle in txn    (13m 59s) -> blocking 2 (9037,9040)
  PID 9010   demo-report-svc    active         (13m 59s) -> blocking 1 (9040)
  PID 9037   demo-lock-waiter1  active         (13m 58s) -> blocking 1 (9040) [blocked by 9028]

[ACTIVE & IN-TXN SESSIONS (7)]
  PID   APP                STATE        XACT     QUERY    STATE_AGE  WAIT                BLOCK
  9009  demo-analytics     active       18m 39s  18m 39s  18m 39s    Timeout:PgSleep     -
    > system/kingbase | select current_database(), pg_sleep(1800);
  9010  demo-report-svc    active       18m 39s  18m 39s  18m 39s    Timeout:PgSleep     blocking 1
    > system/test | /* daily settlement summary */ select count(*), pg_sleep(1800) from public.kbdiag_demo_orders where status in ('NEW', 'PAID');
  9028  demo-lock-holder   idle in txn  18m 39s  18m 39s  18m 39s    Client:ClientRead   blocking 2
    > system/test | update public.kbdiag_demo_orders set status = 'LOCKED' where id = 1;
  9037  demo-lock-waiter1  active       18m 38s  18m 38s  18m 38s    Lock:transactionid  blocking 1; by 9028
    > system/test | update public.kbdiag_demo_orders set amount = amount + 1 where id = 1;
  9040  demo-ddl-waiter2   active       18m 37s  18m 37s  18m 37s    Lock:relation       by 9010,9028,9037
    > system/test | alter table public.kbdiag_demo_orders add column note text;

[TOP SOURCES (8 groups)]
  COUNT  ACT  TXN  USER    DB        APP               CLIENT
  3      0    1    system  test      demo-billing-job  local
  3      0    0    system  test      demo-order-svc    local
  ...

[NEXT]
  - lock blocking detected (sessions verdict only judges idle-in-txn): kbdiag locks
  - inspect top direct blocker: kbdiag session 9028
```

- **Key columns**:
  - `xact` / `query` / `state_age`: age since transaction start, current/last statement start, and current state change (`state_age` is what matters for `idle in txn`; `aborted` transactions show `-` for `xact`).
  - `block`: `blocking N` counts distinct direct waiters (not full subtree; shows `blocking >=N` when capped at 50 PIDs); `blocked by <pids>` shows direct blockers (`2PC` for prepared transactions, `?` when unobservable).

#### Dual-version verification matrix (2026-11-29)

| Environment & build | Role / user | Verified | Status | Remaining |
|---|---|---|---|---|
| `kes8-node1` (`V008R006C009B0014`) | primary / `system` | 13 sessions (slow SQL, `idle in txn`, `aborted`, 3-level lock chain), all 12 flags, `--debug` `v8-base` (`949340f798a1`), invalid flags `64` | `passed` | standby, `kbdiag_ro`/`sys_monitor` matrix, 50-PID budget cap |
| `kes9-node1` (`V009R002C016`) | primary / `system` | `--debug` auto-selected `v9-queryid` (`8944e6cd6432`), 19-col JSON contract, invalid flags `64` | `smoke_ok` | non-null `queryid` workload, standby, privilege matrix |

---

### 5. Next steps

| Signal observed | Next command |
|---|---|
| `blocking N` or `blocked by ...` | `kbdiag lock` or `kbdiag session <blocker_pid>` |
| `session.idle_in_txn` WARN | `kbdiag session <pid>` (check locks & SQL) and `kbdiag txn` (check `xmin` horizon impact) |
| Many `active` sessions on one wait type | `kbdiag session waits` or `kbdiag session --wait-type <type>` |
| Connections approaching limit | `kbdiag status` |

### Historical supplement: waits

Captured on 2026-09-27 (UTC+08) on a local KingbaseES V008R006C009B0014 primary and standby, database `test`, using `~/kbdiag` built from Go source commit `93bf65d` (static linux/amd64 binary). This is lab evidence, not production validation. The sessions in the examples were created by fault-injection scripts: two sessions idle in transaction, two waiting for table locks, and a `pg_sleep(3600)`. PIDs, counts and timings belong to this capture only.

### Usage

```text
kbdiag waits [--json]
```

No options of its own. Connection options are the same as for [`session`]({{< relref "/docs/reference/session" >}}).

### Default output

```bash
~/kbdiag session waits
echo EXIT_CODE=$?
```

```text
waits  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-09-27T13:35:18+08:00)

not idle: 5
  wait               state                sessions  pids
  Lock:relation      active               2         1045724 1046007
  Client:ClientRead  idle in transaction  2         1045715 1045809
  Timeout:PgSleep    active               1         1046088

not shown: 3 idle, 8 background
EXIT_CODE=0
```

- `not idle` groups the sessions that are doing something by wait event and state. `session` counts them and `pids` lists them. The biggest group comes first, since a pile-up is what to look for; on a tie `active` comes first.
- `Lock:relation`: two sessions wait for table locks; who blocks them and for how long is in [`lock`]({{< relref "/docs/reference/lock" >}}).
- `Client:ClientRead` with `idle in transaction`: the sessions wait for their client to send the next statement while holding a transaction open.
- `Timeout:PgSleep` is the injected `pg_sleep`. An active session with no wait event shows `(running)`: on CPU, or in code without a wait event.
- `pids` lists up to 10 PIDs, then `... (+N)`. `--json` has them all.
- `not shown` counts what is left out. `idle` sessions do not answer "where is it stuck". Nor do background processes idling in their main loop (any `Activity` wait, such as a walsender with nothing to send or the checkpointer between checkpoints). A background process stuck on a real wait, for example the checkpointer on `IO:DataFileSync`, is listed with the state `(background)`.

There are no thresholds and no options. Ten sessions waiting on IO can be an incident on one database and routine on another, so waits only reports. A lock wait that is too long is judged by `lock`.

A quiet primary:

```bash
~/kbdiag session waits
echo EXIT_CODE=$?
```

```text
waits  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-09-27T13:34:44+08:00)

not idle: 0

not shown: 3 idle, 8 background
EXIT_CODE=0
```

On a busy primary a walsender catching up may appear with a wait such as `IO:WALRead`; that is normal.

### On a standby

```bash
~/kbdiag session waits
echo EXIT_CODE=$?
```

```text
waits  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-09-27T13:37:21+08:00)

not idle: 1
  wait           state   sessions  pids
  Lock:advisory  active  1         599825

not shown: 3 idle, 4 background
EXIT_CODE=0
```

### Insufficient privilege

Connect as `kbdiag_ro`, which has no monitoring role:

```bash
PGPASSWORD=... ~/kbdiag --host 127.0.0.1 -U kbdiag_ro waits
echo EXIT_CODE=$?
```

```text
waits  UNKNOWN  (KingbaseES V008R006C009B0014, primary, kbdiag_ro@remote, 2026-09-27T13:35:27+08:00)

not idle: 0

not shown: 1 background, 15 hidden (state unknown)
redacted: 15 rows of wait.summary hide wait, state (insufficient_privilege; grant sys_monitor)
EXIT_CODE=3
```

- Other users' sessions have no visible wait event or state. They may be idle or not, so they are counted as `hidden (state unknown)`, not as idle. Sessions that turned off `track_activities` are counted as `untracked (state unknown)` for the same reason.
- With hidden sessions kbdiag cannot claim nothing is waiting, so the verdict is UNKNOWN, exit code 3. Grant `sys_monitor` to see everything.

### JSON

`--json` has every group, idle and background ones included, with the full PID lists: `wait_event_type`, `wait_event`, `state`, `session` and `pids`.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | OK |
| 3 | UNKNOWN: data not collected or not visible |
| 64 | Usage error |
| 69 | Cannot connect |

[Back to the manual]({{< relref "/docs/reference" >}})

## 5. What to do next

| Signal | Next step |
|---|---|
| Session waits for a lock | `kbdiag lock --tree` to inspect the full blocking chain |
| Waits cluster around an event | `kbdiag session waits` to inspect the distribution |
| Operation reports a phase | `kbdiag progress` to inspect phase and remaining work |
| Long transaction or old xmin | `kbdiag txn` to inspect active and prepared transactions |
