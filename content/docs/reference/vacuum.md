---
title: "vacuum: diagnostic field card"
description: "Current-database dead tuples, autovacuum settings and progress, optionally filtered by schema."
weight: 100
aliases: ["/docs/reference/maint/"]
---

> Historical evidence retains original command names, operation IDs, PIDs and counters. Old routes inside captures are not current recipes; use section 2. JSON operation IDs remain compatible. Renaming a page does not upgrade untested branches to passed.

## 1. When to run (scope & boundaries)

Current-database dead tuples, autovacuum settings and progress, optionally filtered by schema.

## 2. Common recipes

```bash
kbdiag vacuum
kbdiag vacuum --schema app
kbdiag vacuum --limit 20
```

## 3. SQL executed & production impact

Reads statistics, reloptions and maintenance settings, never executes VACUUM. Dead tuples are estimates, not proof of bloat. Being due with autovacuum enabled is not itself a failure; standby-local maintenance statistics can be not_applicable.

## 4. Reading the output & dual-version validation matrix

Vacuum thresholds combine threshold, scale factor and estimated rows; table options can override defaults. A table past threshold with autovacuum enabled is merely due, not proof that autovacuum failed. Freeze compares database ages with server limits; investigate old transactions, prepared transactions and slot xmin when age is high.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S4 UPDATE/DELETE with table autovacuum disabled: target vacuum.table_disabled WARN/1, decoy unflagged; cleanup OK/0. |
| KES V8 standby | `not_applicable` | `KingbaseES V008R006C009B0014`; Standby-local maintenance statistics not_applicable; no standby vacuum fault injection. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S4 UPDATE/DELETE with table autovacuum disabled: target vacuum.table_disabled WARN/1, decoy unflagged; cleanup OK/0. |
| KES V9 standby | `not_applicable` | `KingbaseES V009R002C016`; Standby-local maintenance statistics not_applicable; no standby vacuum fault injection. |


### 4.1 Real captures

These are sanitized November 29 lab captures from baseline `ca116f2` (including `a5ecce8` and `8ffcefb`). Only this domain's captures are listed; another command or a primary injection is not credited to this node. Uncaptured branches remain not_run / L1/L2_only.

**V8 live excerpt** — `v8/s4-vacuum.txt`, code `a5ecce8`.

```text
[OVERVIEW]
  WARN | vacuum
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:36:15Z | db=test
[FINDINGS]
  WARN vacuum.table_disabled: table kb_s4.dead has 18000 dead tuples, past its autovacuum threshold 1250, but
    autovacuum is off for it (autovacuum_enabled=off): nothing will clean it
[SETTINGS]
  autovacuum    on  (3 workers, naptime 1m 0s)
  track_counts  on
  threshold     50 + 0.2 x reltuples
[RUNNING]
  0
[TABLES IN TEST]
  2, most dead tuples first
  table        dead   live  threshold  due  autovacuum  last autovacuum  last vacuum
  kb_s4.dead   18000  6000  1250       yes  off         never            never
  kb_s4.decoy  0      1     50         -    on          never            never
```

**V9 live excerpt** — `v9/s4-vacuum.txt`, code `8ffcefb`.

```text
[OVERVIEW]
  WARN | vacuum
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:32:03Z | db=test
[FINDINGS]
  WARN vacuum.table_disabled: table kb_s4.dead has 14999 dead tuples, past its autovacuum threshold 2050, but
    autovacuum is off for it (autovacuum_enabled=off): nothing will clean it
[SETTINGS]
  autovacuum    on  (3 workers, naptime 1m 0s)
  track_counts  on
  threshold     50 + 0.2 x reltuples
[RUNNING]
  0
[TABLES IN TEST]
  2, most dead tuples first
  table        dead   live  threshold  due  autovacuum  last autovacuum  last vacuum
  kb_s4.dead   14999  5001  2050       yes  off         never            never
  kb_s4.decoy  0      0     49.8       -    on          never            never
```

### Historical supplement: vacuum

Captured on 2026-10-07 (UTC+08) on a local KingbaseES V008R006C009B0014 primary and standby, database `test`, using `~/kbdiag` built from Go source commit `96c874f` (static linux/amd64 binary). This is lab evidence, not production validation. The WARN example was created by an injection script: it made table `public.kbdiag_inj_dead` with `autovacuum_enabled=off`, inserted 10000 rows and deleted 5000, so the table holds 5000 dead tuples that nothing will clean. Values belong to this capture only.

### Usage

```text
kbdiag vacuum [--limit N] [--json]
```

| Option | Effect |
|---|---|
| `--limit N` | Show at most N tables; default 20, `0` for all |
| `--json` | Print JSON |

Connection options are the same as for [`session`]({{< relref "/docs/reference/session" >}}). `--limit` only trims the table list; the findings cover every table. `vacuum` looks at the database you are connected to (default `test`).

### Healthy primary

```bash
~/kbdiag vacuum
echo EXIT_CODE=$?
```

```text
vacuum  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:20:54+08:00)

settings
  autovacuum    on  (3 workers, naptime 1m 0s)
  track_counts  on
  threshold     50 + 0.2 x reltuples

running: 0

tables in test: 98, most dead tuples first
  table                             dead  live  threshold  due  autovacuum  last autovacuum  last vacuum
  sysmac.sysmac_policy              0     0     50.2       -    on          never            never
  sysmac.sysmac_level               0     0     50.8       -    on          never            never
  sysmac.sysmac_compartment         0     0     50         -    on          never            never
  sysmac.sysmac_label               0     0     50.8       -    on          never            never
  sysmac.sysmac_policy_enforcement  0     0     50         -    on          never            never
  sysmac.sysmac_user                0     0     50         -    on          never            never
  sysmac.sysmac_obj                 0     0     50         -    on          never            never
  sysmac.sysmac_column_label        0     0     50         -    on          never            never
  sys_hm.check_type                 0     0     50.4       -    on          never            never
  sys_hm.hm_run_t                   0     0     50         -    on          never            never
  sys_hm.check_param                0     0     50.2       -    on          never            never
  sys.dual                          0     0     50.2       -    on          never            never
  sys_catalog._kingbase_loginfo     0     0     50         -    on          never            never
  public.t1                         0     0     50         -    on          never            never
  public.t_perf_test                0     0     20050      -    on          never            never
  kdb_schedule.kdb_jobagent         0     0     50         -    on          never            never
  kdb_schedule.kdb_jobclass         0     0     50         -    on          never            never
  kdb_schedule.kdb_action           0     0     50         -    on          never            never
  kdb_schedule.kdb_schedule         0     0     50         -    on          never            never
  kdb_schedule.kdb_schedule_job     0     0     50         -    on          never            never
  ... 78 more not shown (--limit 0 shows all)
EXIT_CODE=0
```

- `settings` shows whether `autovacuum` and `track_counts` are on, the workers and naptime, and the trigger formula (`threshold` + scale factor x `reltuples`).
- `running` lists VACUUMs in progress, with how far each has got (see [`progress`]({{< relref "/docs/reference/progress" >}})). None here.
- `tables` is ordered by dead tuples. `threshold` is the autovacuum trigger line for that table, computed the way the server does it (float4, and per-table `reloptions` override the global values). `due` says whether the dead tuples are past that line. `autovacuum` is the table's own switch.
- The list is sorted by dead tuples, and the top rows have 0, so no table is due. `last autovacuum never` on every table only says autovacuum never had to run on these tables since the statistics reset.

### Standby

```bash
~/kbdiag vacuum
echo EXIT_CODE=$?
```

```text
vacuum  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-10-07T17:21:01+08:00)

settings
  autovacuum    on  (3 workers, naptime 1m 0s)
  track_counts  on
  threshold     50 + 0.2 x reltuples

running: not_applicable  (standby: autovacuum does not run here; run on the primary)

tables in test: not_applicable  (standby: table statistics are local to each node and stay 0 here; run on the primary)
EXIT_CODE=0
```

Table statistics are local to each node and stay 0 on a standby, and autovacuum does not run there, so `running` and `tables` are `not_applicable`. The settings are still shown. Run `vacuum` on the primary.

### A table that nobody will clean

```bash
~/kbdiag vacuum
echo EXIT_CODE=$?
```

```text
vacuum  WARN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:21:12+08:00)

[WARN] vacuum.table_disabled  table public.kbdiag_inj_dead has 5000 dead tuples, past its autovacuum threshold 2050, but autovacuum is off for it (autovacuum_enabled=off): nothing will clean it
  fix: VACUUM public.kbdiag_inj_dead  # connected to database test; turn autovacuum back on with ALTER TABLE ... RESET (autovacuum_enabled) unless it was turned off on purpose
  verify: kbdiag txn  # if dead tuples remain after VACUUM: the oldest transaction holding back the horizon
  verify: kbdiag slots  # or a replication slot's xmin

settings
  autovacuum    on  (3 workers, naptime 1m 0s)
  track_counts  on
  threshold     50 + 0.2 x reltuples

running: 0

tables in test: 99, most dead tuples first
  table                             dead  live  threshold  due  autovacuum  last autovacuum  last vacuum
  public.kbdiag_inj_dead            5000  5000  2050       yes  off         never            never
  sysmac.sysmac_policy              0     0     50.2       -    on          never            never
  sysmac.sysmac_level               0     0     50.8       -    on          never            never
  sysmac.sysmac_compartment         0     0     50         -    on          never            never
  sysmac.sysmac_label               0     0     50.8       -    on          never            never
  sysmac.sysmac_policy_enforcement  0     0     50         -    on          never            never
  sysmac.sysmac_user                0     0     50         -    on          never            never
  sysmac.sysmac_obj                 0     0     50         -    on          never            never
  sysmac.sysmac_column_label        0     0     50         -    on          never            never
  sys_hm.check_type                 0     0     50.4       -    on          never            never
  sys_hm.hm_run_t                   0     0     50         -    on          never            never
  sys_hm.check_param                0     0     50.2       -    on          never            never
  sys.dual                          0     0     50.2       -    on          never            never
  sys_catalog._kingbase_loginfo     0     0     50         -    on          never            never
  public.t1                         0     0     50         -    on          never            never
  public.t_perf_test                0     0     20050      -    on          never            never
  kdb_schedule.kdb_jobagent         0     0     50         -    on          never            never
  kdb_schedule.kdb_jobclass         0     0     50         -    on          never            never
  kdb_schedule.kdb_action           0     0     50         -    on          never            never
  kdb_schedule.kdb_schedule         0     0     50         -    on          never            never
  ... 79 more not shown (--limit 0 shows all)
EXIT_CODE=1
```

- `vacuum.table_disabled` is the finding: the table has 5000 dead tuples, past its trigger line 2050, but its own `autovacuum_enabled=off`, so autovacuum will never clean it. The `due` column says `yes` and the `autovacuum` column says `off`.
- It is a WARN: the dead tuples cause bloat later but nothing is broken now. The `fix` line is `VACUUM` on that table (names are quoted like `quote_ident` where needed); if the dead tuples are still there afterwards, something holds the horizon back, which is what the two `verify` lines (`kbdiag txn`, `kbdiag slots`) are for.
- A table that is past its line while autovacuum is on is not reported. That is the normal autovacuum queue, handled once every naptime, and "waiting too long" would need a time threshold that has no objective value. It shows as `due` in the table only.
- The other finding of this command, `vacuum.disabled` (WARN), was not produced in the lab: it means `autovacuum` or `track_counts` is off (taken from the source), so no table is vacuumed automatically any more except for the anti-wraparound vacuum. The `fix` is `ALTER SYSTEM SET <the switch> = on` followed by a reload.
- When `track_counts` is off the table probe is `skipped`: the counters are frozen, so old values are not shown as current.

For the same table seen from the [`table`]({{< relref "/docs/reference/object" >}}) command, see its page.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | OK |
| 1 | WARN |
| 3 | UNKNOWN: data not collected or not visible |
| 64 | Usage error |
| 69 | Cannot connect |

[Back to the manual]({{< relref "/docs/reference" >}})

## 5. What to do next

Verify table settings and progress, then inspect kbdiag txn and kbdiag slots for horizon holders before planning maintenance.
