---
title: "maint: maintenance overview, vacuum and freeze"
description: "Inspect autovacuum, table maintenance clues and database-wide transaction age."
weight: 190
---

> **Evidence baseline**: Command smoke tests ran on barn KES V8/V9 primaries and standbys; section 4 lists exact builds, tested paths and untested branches. Only listed paths are marked `passed`; untested scenarios remain `L1/L2_only` or `not_applicable`.

---

## 1. When to run (scope & boundaries)

`kbdiag maint` summarizes maintenance risks. `maint vacuum` checks table dead tuples, autovacuum thresholds and running vacuum in the current database. `maint freeze` checks transaction age and freeze limits across databases. Their scopes differ: vacuum supports schema filters for table checks; freeze is an instance-wide, database-level overview.

These commands diagnose only; they do not run VACUUM or freeze automatically. Age and dead tuples are signals to verify, not proof of bloat or root cause.

---

## 2. Common recipes

```bash
kbdiag maint
kbdiag maint vacuum
kbdiag maint vacuum --schema app --schema public
kbdiag maint vacuum --limit 20
kbdiag maint freeze
```

Repeat `--schema` to filter table-level vacuum checks. Freeze is database-level and is not schema-filtered. `--limit` caps display; it does not mean only those databases were checked.

---

## 3. SQL executed & production impact

Vacuum reads current-database statistics, table options, maintenance settings and progress views. Statistics are node-local; relevant data is `not_applicable` on a standby. Schema filters apply to table checks.

Freeze reads database-wide transaction ages and server limits across databases; it is not a per-schema or per-table check. V9 transaction IDs can be 64-bit; kbdiag follows detected server capability, so do not infer V9 wraparound age from V8's 32-bit range. Collection is read-only and does not start maintenance operations.

---

## 4. Reading the output & dual-version validation matrix

Vacuum thresholds combine threshold, scale factor and estimated rows; table options can override defaults. A table past threshold with autovacuum enabled is merely due, not proof that autovacuum failed. Freeze compares database ages with server limits; investigate old transactions, prepared transactions and slot xmin when age is high.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; Live `maint`, `maint vacuum` and `maint freeze` passed (exit 0); threshold/near-wraparound cases were not induced (`L1/L2_only`). |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Live `maint`, `maint vacuum` and `maint freeze` passed (exit 0); vacuum/autovacuum local statistics were `not_applicable` on standby. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; Live `maint`, `maint vacuum` and `maint freeze` passed (exit 0); 8-byte xid capability was identified, but near-wraparound cases were not induced (`L1/L2_only`). |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Live `maint`, `maint vacuum` and `maint freeze` passed (exit 0); standby vacuum/autovacuum statistics were `not_applicable`; 8-byte xid edge cases remain `L1/L2_only`. |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Table is past autovacuum threshold | Check table reloptions, global settings and vacuum progress |
| Autovacuum is disabled | Verify intent and plan a maintenance window; kbdiag does not change settings |
| Database freeze age approaches a limit | Use `kbdiag txn` and `kbdiag slots` to find transactions/slots holding xmin |
| Standby maintenance statistics are unavailable | Run table-level vacuum diagnostics on the primary |
