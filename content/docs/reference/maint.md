---
title: "maint: maintenance overview, vacuum and freeze"
description: "Inspect autovacuum, table maintenance clues and database-wide transaction age."
weight: 190
---

> **Live evidence (2026-11-29)**: V8/V9 real S1–S6, S8 and S9 fault injection and controlled stress completed; S7 permissions/compatibility were separately verified read-only. Section 4 is node-specific: primary injections are not credited to standbys. Excerpts preserve actual PIDs/counters, with sensitive values sanitized; snapshot values are not fixed thresholds.

---

## 1. When to run (scope & boundaries)

`kbdiag maint` summarizes maintenance risks. `maint vacuum` checks table dead tuples, autovacuum thresholds and running vacuum in the current database. `maint freeze` retains instance-wide database ages and freeze limits, plus table evidence in the current database. Both commands support schema filters for table evidence; database horizons stay instance-wide.

These commands diagnose only; they do not run VACUUM or freeze automatically. Age and dead tuples are signals to verify, not proof of bloat or root cause.

---

## 2. Common recipes

```bash
kbdiag maint
kbdiag maint vacuum
kbdiag maint vacuum --schema app --schema public
kbdiag maint vacuum --limit 20
kbdiag maint freeze
kbdiag maint freeze --schema app
```

Repeat `--schema` to filter table evidence in vacuum or freeze. Database-level freeze ages are not schema-filtered. `--limit` caps display; it does not mean only those databases were checked.

---

## 3. SQL executed & production impact

Vacuum reads current-database statistics, table options, maintenance settings and progress views. Statistics are node-local; relevant data is `not_applicable` on a standby. Schema filters apply to table checks.

Freeze reads database-wide transaction ages, server limits and current-database table evidence. Schema filters affect only table rows. V9 transaction IDs can be 64-bit; kbdiag follows detected server capability, so do not infer V9 wraparound age from V8's 32-bit range. Collection is read-only and does not start maintenance operations.

---

## 4. Reading the output & dual-version validation matrix

Vacuum thresholds combine threshold, scale factor and estimated rows; table options can override defaults. A table past threshold with autovacuum enabled is merely due, not proof that autovacuum failed. Freeze compares database ages with server limits; investigate old transactions, prepared transactions and slot xmin when age is high.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S4: UPDATE/DELETE plus table autovacuum disabled; exactly target gets vacuum.table_disabled WARN/1, decoy unflagged; scoped freeze OK/0; cleanup OK/0. V8 xid width is 4 bytes. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Prior freeze smoke retained; vacuum/autovacuum local statistics not_applicable. No live wraparound or high-xid counter manipulation. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S4: UPDATE/DELETE plus table autovacuum disabled; exactly target gets vacuum.table_disabled WARN/1, decoy unflagged; scoped freeze OK/0; cleanup OK/0. V9 xid width is 8 bytes; the 32-bit PG12 stop limit is explicitly inapplicable. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Prior freeze smoke retained; vacuum/autovacuum local statistics not_applicable. No live wraparound or high-xid counter manipulation. |


### 4.1 Real output examples and evidence scope

Sources are clean captures under local `/tmp/kbdiag-live-examples/v8/` and `v9/`, cross-checked with JSON and exit codes. Integrated code baseline: `ca116f2` (contains `a5ecce8` and `8ffcefb`). Excerpts select relevant sections; values are not invented and untested fault branches are not marked passed.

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

**V9 live excerpt** — `v9/s4-freeze.txt`, code `8ffcefb`.

```text
[OVERVIEW]
  OK | freeze
  KingbaseES V009R002C016 | primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:32:05Z | db=test
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[LIMITS]
  autovacuum_freeze_max_age            10000000000
  autovacuum_multixact_freeze_max_age  20000000000
  xid stop limit                       64-bit xid (32-bit PG12 stop limit not applicable)
```

The summary is not a table-level vacuum scan. A disabled target table is diagnosed by maint vacuum; the decoy stays unflagged. maint freeze --schema limits table evidence, while database horizons remain instance-wide. Real V9 xids were low: 64-bit width/presentation passed, high-xid and wraparound boundaries remain L1/L2_only.

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Table is past autovacuum threshold | Check table reloptions, global settings and vacuum progress |
| Autovacuum is disabled | Verify intent and plan a maintenance window; kbdiag does not change settings |
| Database freeze age approaches a limit | Use `kbdiag txn` and `kbdiag slots` to find transactions/slots holding xmin |
| Standby maintenance statistics are unavailable | Run table-level vacuum diagnostics on the primary |
