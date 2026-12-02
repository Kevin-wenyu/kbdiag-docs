---
title: "sql"
description: "Rank cumulative SQL workload and inspect a signed queryid profile."
weight: 70
aliases: ["/docs/reference/top/"]
---

Find top cumulative statements from `sys_stat_statements` (`sql` / `sql top`), then inspect one signed 64-bit `queryid` profile and its matching active sessions (`sql show`). Never runs `EXPLAIN`.

## Usage

```bash
kbdiag sql                                  # default: top by total execution time
kbdiag sql top --by=calls --limit=20        # time | mean | calls | io | temp
kbdiag sql top --sql-db=app --sql-user=app  # filter cumulative rows + pass to NEXT
kbdiag sql show --id=-8006383000735440858   # signed int64 profile + active sessions
kbdiag sql show -- -8006383000735440858     # negative positional ID (use --)
```

- `--sql-db` and `--sql-user` filter statement rows and appear under `[STATEMENTS]`/`[PROFILE]`; `-d` and `-U` control the diagnostic connection itself.
- Counters are cumulative since the last statistics reset (or retained from earlier collection when `sys_stat_statements.track=none`).

## Example output

```text
sql.show  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, db=test,
    2026-12-02T15:23:05Z)

[PROFILE]
  +- queryid=555503969233108775; cumulative since statistics reset (reset time
     unknown)
  +- scope filter: sql_db=test sql_user=system
  +- dbid=14753 userid=10 queryid=555503969233108775
  |  database=test user=system
  |  calls=1 total=1.25 s mean=1.25 s max=1.25 s rows=1
  |  shared hit=866 read=0 temp written=0 blocks
  |  SQL: SELECT pg_sleep($1) FROM public.kb_sql_day3 WHERE id = $2

[ACTIVE]
  +- current active sessions; separate from cumulative counters
  +- dbid=14753 userid=10 queryid=555503969233108775 pid=92579 age=2s
     wait=Timeout/SysSleep

[NEXT]
  +- kbdiag session 92579
```

- **Separate identities**: equal `queryid` values across different `(dbid, userid)` pairs are listed separately, never summed together.
- **Privilege & capability honesty**: if `queryid` is hidden from a non-monitoring account or `sys_stat_activity.queryid` is absent (such as KES V8R6), `sql show` exits `3` (`UNKNOWN`) with `[REDACTED]` / `[COVERAGE]` instead of claiming no match.

## Alerts & next steps

| Condition | Level | Next step |
|---|---|---|
| High `total` / `temp` / `io` in `sql top` | Info | `kbdiag sql show --id=<queryid>` |
| Matching active PID in `sql show` | Info | `kbdiag session <pid>` |
| `track=none` (0 rows) or hidden `queryid` | `UNKNOWN` (`exit 3`) | Check `sys_stat_statements.track` or run as a monitoring role |
