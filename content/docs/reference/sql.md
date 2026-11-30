---
title: "sql: cumulative statistics and query profile"
description: "Rank cumulative SQL workload and inspect a signed queryid profile."
weight: 70
aliases: ["/docs/reference/top/"]
---

> Historical evidence retains original command names, operation IDs, PIDs and counters. Old routes inside captures are not current recipes; use section 2. JSON operation IDs remain compatible. Renaming a page does not upgrade untested branches to passed.

## 1. When to run (scope & boundaries)

Use `kbdiag sql top` to find statements with high cumulative calls, time, I/O or temporary blocks, then `kbdiag sql show --id=<int64>` for one queryid profile. Query IDs are signed 64-bit integers and may be negative.

Profiles preserve `(dbid, userid, queryid)`. Matching IDs across databases or users remain separate rows and are never blindly merged. Counters accumulate until the stats reset, whose time may be unknown; they do not represent instantaneous load.

## 2. Common recipes

```bash
kbdiag sql top --by=time
kbdiag sql top --by=calls --sql-db=appdb --sql-user=reader --limit=20
kbdiag sql top --by=io
kbdiag sql show --id=-1234567890123456789
kbdiag sql show --id=123 --sql-db=appdb --sql-user=reader
```

`--by` supports time, mean, calls, io and temp. `--sql-db` and `--sql-user` filter statement statistics; they differ from connection flags `-d` and `-U`. `show` accepts the same filters to disambiguate matching identities.

## 3. SQL executed & production impact

Reads the current database's installed `sys_stat_statements` view and, when supported, the activity view. It does not scan application tables or execute statements, and **never runs automatic online EXPLAIN**. `--debug` shows query templates, variants, row counts and elapsed time.

Active sessions are correlated only when capability detection confirms `sys_stat_activity.queryid`. V9 can correlate when that capability exists. V8 lacks the column and reports correlation as `unavailable`; it never pretends to match by SQL text equality. A DBA can obtain a plan manually in an approved environment.

## 4. Reading the output & dual-version validation matrix

`top` shows cumulative profiles; it does not prove a statement is running now. `show` keeps each `(dbid, userid, queryid)` identity separate. Active rows are a point-in-time snapshot, and query text may be masked by privileges.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S6: tracking temporarily enabled; filtered top time/calls and negative-id show OK/0; no automatic EXPLAIN; tracking restored to none. V8 active correlation explicitly unavailable: no activity queryid. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Prior tracking-disabled smoke retained; live cumulative rows/correlation not retested on standby. V8 lacks activity queryid; V9 capability alone is not evidence of a live match. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S6: tracking temporarily enabled; filtered top time/calls and negative-id show OK/0; no automatic EXPLAIN; tracking restored to none. V9 negative queryid matched the live active PID. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Prior tracking-disabled smoke retained; live cumulative rows/correlation not retested on standby. V8 lacks activity queryid; V9 capability alone is not evidence of a live match. |


### 4.1 Real output examples and evidence scope

Sources are clean captures under local `/tmp/kbdiag-live-examples/v8/` and `v9/`, cross-checked with JSON and exit codes. Integrated code baseline: `ca116f2` (contains `a5ecce8` and `8ffcefb`). Excerpts select relevant sections; values are not invented and untested fault branches are not marked passed.

**V8 live excerpt** — `v8/s6-show.txt`, code `a5ecce8`.

```text
sql.show  OK  (primary, system@local, db=test, 2026-11-29T15:36:27Z)

[PROFILE]
  +- queryid=-8055714511315704325; cumulative since statistics reset (reset time unknown)
  +- dbid=14734 userid=10 queryid=-8055714511315704325
  |  database=test user=system
  |  calls=6 total=8.06 ms mean=1.34 ms max=1.42 ms rows=6
  |  shared hit=294 read=0 temp written=0 blocks
  |  SQL: SELECT sum(i*i) FROM generate_series($1,$2) i

[ACTIVE]
  +- current active sessions; separate from cumulative counters
  +- unavailable: unavailable: sys_stat_activity.queryid capability is absent

[NEXT]
  +- kbdiag sessions; kbdiag session <pid> for a matching identity
  +- Review workload and obtain a plan in an approved environment; no online EXPLAIN is run
```

**V9 live excerpt** — `v9/s6-live-show.txt`, code `8ffcefb`.

```text
sql.show  OK  (primary, system@local, db=test, 2026-11-29T15:35:43Z)

[PROFILE]
  +- queryid=-7832994552598117597; cumulative since statistics reset (reset time unknown)
  +- dbid=14753 userid=10 queryid=-7832994552598117597
  |  database=test user=system
  |  calls=0 total=0.00 ms mean=0.00 ms max=0.00 ms rows=0
  |  shared hit=66 read=0 temp written=0 blocks
  |  SQL: select pg_sleep($1), $2

[ACTIVE]
  +- current active sessions; separate from cumulative counters
  +- dbid=14753 userid=10 queryid=-7832994552598117597 pid=35128 age=6.6646 wait=Timeout/SysSleep

[NEXT]
  +- kbdiag sessions; kbdiag session <pid> for a matching identity
  +- Review workload and obtain a plan in an approved environment; no online EXPLAIN is run
```

V8 unavailable means missing capability, not zero active sessions. V9 matches the live PID by (dbid, userid, queryid), independently confirmed through sys_stat_activity.queryid; it does not match by SQL text. Collection was temporarily enabled for the test and restored to none. No automatic online EXPLAIN ran.

### Historical supplement: tracking disabled


Captured on 2026-10-07 (UTC+08) on a local KingbaseES V008R006C009B0014 primary and standby, database `test`, using `~/kbdiag` built from Go source commit `96c874f` (static linux/amd64 binary). This is lab evidence, not production validation. Nothing was injected. In the lab `sys_stat_statements.track` is `none` on both nodes, so statements are not being collected and `top` has no rows to show. This page shows that case, which is what the lab really looks like. The case with statistics on was not captured (see the last section).

### Usage

```text
kbdiag top [--limit N] [--by time|mean|calls|io|temp] [--json]
```

| Option | Effect |
|---|---|
| `--limit N` | Show at most N statements; default 20, `0` for all |
| `--by ORDER` | Sort by `time` (total execution time, the default), `mean` (time per call), `calls`, `io` (blocks read) or `temp` (temp blocks written). It is a sort, not a filter |
| `--json` | Print JSON |

Anything else for `--by` is a usage error (exit code 64). Connection options are the same as for [`sessions`]({{< relref "/docs/reference/session" >}}).

### Statements not being collected

```bash
~/kbdiag sql top
echo EXIT_CODE=$?
```

```text
top  UNKNOWN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:20:58+08:00)

statements: skipped  (sys_stat_statements.track=none: statements are not being collected; set it to top or all)
EXIT_CODE=3
```

- `skipped` with the reason written out, and the verdict is UNKNOWN: an empty table with an OK would claim "no expensive SQL" when nothing was measured. The standby (kes-node2) prints the same.
- The switch to turn it on is `sys_stat_statements.track` (`top` or `all`). Two other reasons get their own text: the library is not in `shared_preload_libraries` (needs a restart), or the extension is not installed in this database (`CREATE EXTENSION sys_stat_statements`, or use `-d`).
- The view is read from the schema where `sys_extension` says the extension lives, not through the `search_path`: a view of the same name in `public` could otherwise feed kbdiag false numbers.
- This connection's `track=none` does not by itself mean no data (a role or database can set it, and `save=on` keeps old data), so kbdiag reads the view anyway and writes `skipped` only when there is no row at all.

### With statistics on: not captured

Taken from the source, not captured: with statements collected, the output is a table with the columns `total`, `share`, `calls`, `mean`, `rows`, `read`, `temp`, `user`, `database` and `query`, under a header that says the numbers are cumulative since the last reset.

- `share` is the statement's part of all execution time, the direct answer to "where does the database's time go". Which SQL is too expensive has no objective line, so `top` only shows and has no findings.
- The numbers are cumulative since the last statistics reset. This version has no `sys_stat_statements_info`, so the reset time cannot be read, and the header says so. `read` and `temp` are blocks.
- With `track=all`, statements run inside functions count again inside their callers, so the shares add up to more than 100%, and the text says so. With `track=none` and rows present, it says they were collected earlier, or for roles and databases that set `track` themselves.
- Times use the unit that fits the size (0.09 ms, 503 ms, 1.75 s). A query that this account may not see is `?`.
- `top --interval` (the last N seconds) is not part of this version.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | OK: statements collected |
| 3 | UNKNOWN: data not collected or not visible |
| 64 | Usage error, including an invalid `--by` |
| 69 | Cannot connect |

[Back to the manual]({{< relref "/docs/reference" >}})

## 5. What to do next

| Signal | Next step |
|---|---|
| High cumulative time/calls | Use `sql show --id=<queryid>` to inspect identity, counters and window |
| Same ID appears for multiple identities | Check dbid/userid and filter by database or user |
| Matching active session exists | Use `kbdiag session <pid>` to inspect state and waits |
| An execution plan is needed | Have a DBA run EXPLAIN manually in an approved environment; kbdiag does not do it |
