---
title: "obj: object inventory and diagnostics"
description: "Survey objects by schema and drill into tables, indexes and sequences."
weight: 180
---

> **Evidence baseline**: Command smoke tests ran on barn KES V8/V9 primaries and standbys; section 4 lists exact builds, tested paths and untested branches. Only listed paths are marked `passed`; untested scenarios remain `L1/L2_only` or `not_applicable`.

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
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; Live `obj`, table list, `obj table sys_hm.check_param`, `obj table --schema=test`, `obj index`, `obj seq` and schema-filtered sequence smoke tests passed (exit 0); `--exact`, partition, invalid/unused-index and alternate-order cases remain `L1/L2_only`. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Live `obj`, table list, `obj table sys_hm.check_param`, `obj table --schema=test`, `obj index`, `obj seq` and schema-filtered sequence smoke tests passed (exit 0); `--exact`, partition, invalid/unused-index and alternate-order cases remain `L1/L2_only`. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; Live `obj`, table list, `obj table sys_hm.check_param`, `obj table --schema=test`, `obj index`, `obj seq` and schema-filtered sequence smoke tests passed (exit 0); `--exact`, partition, invalid/unused-index and alternate-order cases remain `L1/L2_only`. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Live `obj`, table list, `obj table sys_hm.check_param`, `obj table --schema=test`, `obj index`, `obj seq` and schema-filtered sequence smoke tests passed (exit 0); `--exact`, partition, invalid/unused-index and alternate-order cases remain `L1/L2_only`. |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Table size or partition distribution looks unusual | `obj table <name>`; inspect parent and leaves separately |
| Many dead tuples or stale maintenance | Verify statistics, autovacuum settings and maintenance window on the primary |
| Invalid or zero-scan index | Check constraint role, reset window and node role; do not drop based only on zero scans |
| Low HOT or many sequential scans | Compare updated columns, fillfactor, selectivity and real workload |
| Freeze age/xmin looks concerning | Use `kbdiag maint freeze` and `kbdiag txn` to investigate old transactions/slots |
