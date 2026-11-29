---
title: "obj: object inventory and diagnostics"
description: "Survey objects by schema and drill into tables, indexes and sequences."
weight: 180
---

> **Live evidence (2026-11-29)**: V8/V9 real S1–S6, S8 and S9 fault injection and controlled stress completed; S7 permissions/compatibility were separately verified read-only. Section 4 is node-specific: primary injections are not credited to standbys. Excerpts preserve actual PIDs/counters, with sensitive values sanitized; snapshot values are not fixed thresholds.

---

## 1. When to run (scope & boundaries)

Use `obj` / `obj summary` to survey the current database, then drill into `obj table [name]`, `obj index [name]` or `obj seq [name]`. Repeat `--schema app --schema public` to select schemas; `--all-schemas` includes every schema and cannot be combined with `--schema`.

Default inventory does not request exact size for each object or proactively lock objects. `--exact` calls size functions for a bounded set and may wait for locks, so always set a finite `--exact-budget`. Table diagnostics offer six clues, not root-cause certainty, and never call for automatic DROP INDEX.

---

## 2. Common recipes

```bash
kbdiag obj
kbdiag obj summary --schema app --schema public
kbdiag obj summary --all-schemas
kbdiag obj summary --schema app --exact --exact-budget 20
kbdiag obj table orders
kbdiag obj index orders_pkey
kbdiag obj seq order_id_seq
```

The default `obj` entry is the summary view. `--schema` is repeatable; exact sizes are bounded by the budget. Check partial/skipped counts in the output.

---

## 3. SQL executed & production impact

Default summaries and lists read catalogs and statistics without calling size functions for every object, avoiding relation locks for exact sizing. `--exact` calls relation-size functions and may wait for locks; assess the maintenance window and cap the budget.

`obj table` presents six diagnostic clues: size and heap/index/TOAST breakdown with partition parent/leaf context; vacuum/analyze lag and dead-tuple ratio; invalid and zero-scan indexes with PK/UNIQUE safeguards and reset/standby caveats; HOT update ratio; sequential scans; and freeze age/xmin horizon. These are clues, not certain causes, and do not recommend automatic DROP INDEX.

---

## 4. Reading the output & dual-version validation matrix

Start with the summary to narrow schemas and objects. A partition parent has no leaf storage of its own; inspect leaves separately to avoid double counting. `idx_scan=0` depends on reset window and standby-local statistics, and PK/UNIQUE indexes also enforce constraints. HOT ratio is defined only when updates occurred.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S3: multi-schema scope, partition parent/leaves, bounded exact sizing, six table clues, unused/invalid indexes and exhausted sequence verified. Inventory 0; exhausted sequence FAIL/2; cleanup 0. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Prior catalog/scoped-object smoke retained; no standby object fault injection. Node-local index usage is not a primary-workload verdict. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S3: multi-schema scope, partition parent/leaves, bounded exact sizing, six table clues, unused/invalid indexes and exhausted sequence verified. Inventory 0; exhausted sequence FAIL/2; cleanup 0. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Prior catalog/scoped-object smoke retained; no standby object fault injection. Node-local index usage is not a primary-workload verdict. |


### 4.1 Real output examples and evidence scope

Sources are clean captures under local `/tmp/kbdiag-live-examples/v8/` and `v9/`, cross-checked with JSON and exit codes. Integrated code baseline: `ca116f2` (contains `a5ecce8` and `8ffcefb`). Excerpts select relevant sections; values are not invented and untested fault branches are not marked passed.

**V8 live excerpt** — `v8/s3-partitioned.txt`, code `a5ecce8`.

```text
obj.tables  OK  (primary, system@local, db=test, 2026-11-29T15:34:16Z)
[OVERVIEW]
  verdict OK
  scope=current database, schemas=kb_s1
  user=system  location=local

[TABLES]  3 rows  by=size
  table            partition  self est.  subtree est.  exact  rows  live  dead  seq scans
  kb_s1.assets     parent     0 bytes    240 kB        -      2000  -     -     -
  kb_s1.assets_p1  leaf       120 kB     120 kB        -      1000  1000  0     0
  kb_s1.assets_p2  leaf       120 kB     120 kB        -      1000  1000  0     0
  partitioned filter: parent and leaf rows; parent self size is separate from subtree
```

**V9 live excerpt** — `v9/s3-partitioned.txt`, code `8ffcefb`.

```text
obj.tables  OK  (primary, system@local, db=test, 2026-11-29T15:39:20Z)
[OVERVIEW]
  verdict OK
  scope=current database, schemas=kb_s1
  user=system  location=local

[TABLES]  3 rows  by=size
  table         partition  self est.  subtree est.  exact  rows  live  dead  seq scans
  kb_s1.parts   parent     0 bytes    32 kB         -      199   0     0     0
  kb_s1.part_a  leaf       16 kB      16 kB         -      99    99    0     0
  kb_s1.part_b  leaf       16 kB      16 kB         -      100   100   0     0
  partitioned filter: parent and leaf rows; parent self size is separate from subtree
```

**V9 live excerpt** — `v9/s3-table.txt`, code `8ffcefb`.

```text
[1 SIZE / STORAGE]
  +- total=216 kB heap=168 kB indexes=40 kB TOAST=8192 bytes
  +- relation-local storage; partition leaves report their own heap/indexes/TOAST
  [NEXT] kbdiag obj tables --all-schemas; inspect partition leaves separately before summing storage

[2 VACUUM / ANALYZE]
  +- dead=0 live=1001 dead ratio=0.0%; modified since analyze=1001; vacuum=unknown/never recorded auto=unknown/never
     recorded analyze=7s ago auto=unknown/never recorded; estimates and lag alone do not prove bloat
  [NEXT] Review kbdiag maint vacuum and table statistics on the primary; check collection and last maintenance times

[3 INDEX HEALTH]
  +- invalid_idx: INVALID (!indisvalid), investigate interrupted build or validation; invalid_idx: idx_scan=0; PK/UNIQUE
     constraint guard: may enforce integrity despite zero reads; unused_idx: idx_scan=0; candidate for workload review
     only; counts since unknown reset, node-local (standby counters are unavailable)
  [NEXT] Inspect validity and constraints; zero scans alone never justify removal; verify reset window and standby role

[4 HOT UPDATES]
  +- no updates recorded; HOT ratio is undefined (not 0%)
  [NEXT] Review indexed columns and page free space/fillfactor against the actual update workload

[5 SEQUENTIAL SCANS]
  +- seq_scan=2 idx_scan=0; cumulative since unknown reset
  [NEXT] Review kbdiag sql top and workload selectivity; sequential scans can be appropriate for bulk reads

[6 FREEZE / XMIN HORIZON]
  +- frozen XID age=3; age alone does not identify the xmin holder; autovacuum_freeze_max_age=10000000000
  [NEXT] kbdiag maint freeze; kbdiag txn; inspect old transactions, prepared transactions and slot xmin before
         remediation
```

**V8 live excerpt** — `v8/s3-invalid.txt`, code `a5ecce8`.

```text
obj.indexes  OK  (primary, system@local, db=test, 2026-11-29T15:34:19Z)
[OVERVIEW]
  verdict OK
  scope=current database, schemas=kb_s1
  user=system  location=local

[INDEXES]  1 rows  by=size
  index             table      estimated  exact  scans  identity  status
  kb_s1.kb_invalid  kb_s1.dup  0 bytes    -      0      unique    not ready
```

**V9 live excerpt** — `v9/s3-seq.txt`, code `8ffcefb`.

```text
[OVERVIEW]
  FAIL | seq
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:39:28Z | db=test
[FINDINGS]
  FAIL seq.exhausted: sequence kb_s1.exhausted (bigint) is at 3, its limit is 3: nextval fails, so inserts that use it
    fail
[SEQUENCES IN TEST]
  1, most used first
  sequence         type    last  limit  used     left
  kb_s1.exhausted  bigint  3     3      100.00%  0
```

Parent self estimates are zero; parent subtree is the sum of leaf estimates (V8 240 KiB, V9 32 KiB). Do not add parent subtree and leaves again. Exact table storage includes different auxiliary storage and must not be mixed with heap page estimates. Invalid-index inventory can exit 0 while explicitly showing invalid rows; only the exhausted sequence here exits 2.

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Table size or partition distribution looks unusual | `obj table <name>`; inspect parent and leaves separately |
| Many dead tuples or stale maintenance | Verify statistics, autovacuum settings and maintenance window on the primary |
| Invalid or zero-scan index | Check constraint role, reset window and node role; do not drop based only on zero scans |
| Low HOT or many sequential scans | Compare updated columns, fillfactor, selectivity and real workload |
| Freeze age/xmin looks concerning | Use `kbdiag maint freeze` and `kbdiag txn` to investigate old transactions/slots |
