---
title: "sql: cumulative statistics and query profile"
description: "Rank cumulative SQL workload and inspect a signed queryid profile."
weight: 175
---

> **Evidence baseline**: Command smoke tests ran on barn KES V8/V9 primaries and standbys; section 4 lists exact builds, tested paths and untested branches. Only listed paths are marked `passed`; untested scenarios remain `L1/L2_only` or `not_applicable`.

---

## 1. When to run (scope & boundaries)

Use `kbdiag sql top` to find statements with high cumulative calls, time, I/O or temporary blocks, then `kbdiag sql show --id=<int64>` for one queryid profile. Query IDs are signed 64-bit integers and may be negative.

Profiles preserve `(dbid, userid, queryid)`. Matching IDs across databases or users remain separate rows and are never blindly merged. Counters accumulate until the stats reset, whose time may be unknown; they do not represent instantaneous load.

---

## 2. Common recipes

```bash
kbdiag sql top --by=time
kbdiag sql top --by=calls --sql-db=appdb --sql-user=reader --limit=20
kbdiag sql top --by=io
kbdiag sql show --id=-1234567890123456789
kbdiag sql show --id=123 --sql-db=appdb --sql-user=reader
```

`--by` supports time, mean, calls, io and temp. `--sql-db` and `--sql-user` filter statement statistics; they differ from connection flags `-d` and `-U`. `show` accepts the same filters to disambiguate matching identities.

---

## 3. SQL executed & production impact

Reads the current database's installed `sys_stat_statements` view and, when supported, the activity view. It does not scan application tables or execute statements, and **never runs automatic online EXPLAIN**. `--debug` shows query templates, variants, row counts and elapsed time.

Active sessions are correlated only when capability detection confirms `sys_stat_activity.queryid`. V9 can correlate when that capability exists. V8 lacks the column and reports correlation as `unavailable`; it never pretends to match by SQL text equality. A DBA can obtain a plan manually in an approved environment.

---

## 4. Reading the output & dual-version validation matrix

`top` shows cumulative profiles; it does not prove a statement is running now. `show` keeps each `(dbid, userid, queryid)` identity separate. Active rows are a point-in-time snapshot, and query text may be masked by privileges.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `not_applicable` | `KingbaseES V008R006C009B0014`; `sys_stat_statements.track=none`; `sql`/`sql top` correctly returned UNKNOWN (exit 3). No statement rows existed, so `sql show --id` was `not_applicable`; active queryid correlation remains `L1/L2_only`. |
| KES V8 standby | `not_applicable` | `KingbaseES V008R006C009B0014`; `sys_stat_statements.track=none`; `sql`/`sql top` correctly returned UNKNOWN (exit 3). No statement rows existed, so `sql show --id` was `not_applicable`; active queryid correlation remains `L1/L2_only`. |
| KES V9 primary | `not_applicable` | `KingbaseES V009R002C016`; `sys_stat_statements.track=none`; `sql`/`sql top` correctly returned UNKNOWN (exit 3). No statement rows existed, so `sql show --id` was `not_applicable`; active queryid correlation remains `L1/L2_only`. |
| KES V9 standby | `not_applicable` | `KingbaseES V009R002C016`; `sys_stat_statements.track=none`; `sql`/`sql top` correctly returned UNKNOWN (exit 3). No statement rows existed, so `sql show --id` was `not_applicable`; active queryid correlation remains `L1/L2_only`. |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| High cumulative time/calls | Use `sql show --id=<queryid>` to inspect identity, counters and window |
| Same ID appears for multiple identities | Check dbid/userid and filter by database or user |
| Matching active session exists | Use `kbdiag session <pid>` to inspect state and waits |
| An execution plan is needed | Have a DBA run EXPLAIN manually in an approved environment; kbdiag does not do it |
