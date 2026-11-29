---
title: "txn: transactions and xmin horizon"
description: "Find long transactions, prepared transactions and clues to the oldest xmin holder."
weight: 200
---

> **Evidence baseline**: 2.0 code and L1/L2 tests; KES V8/V9 barn live acceptance is pending, so both are **L1/L2_only**.

---

## 1. When to run (scope & boundaries)

Run `kbdiag txn` when vacuum cannot advance, table freeze age rises or long transactions are reported. It summarizes active transactions and prepared 2PC and helps identify the oldest xid/xmin horizon holder. Long and prepared transactions raise WARN at their configured thresholds; the command does not commit or roll back.

A standby cannot see prepared transactions on the primary, so that portion is `not_applicable` and should be checked on the primary. Verify horizon clues against replication slots and sessions; age alone does not establish a cause.

---

## 2. Common recipes

```bash
kbdiag txn
kbdiag txn --xact-warn 600 --prepared-warn 600
kbdiag txn --json
```

`--xact-warn` and `--prepared-warn` set warning ages for active and prepared transactions. `--limit` caps displayed rows; it does not narrow horizon judgment.

---

## 3. SQL executed & production impact

Reads activity, prepared-transaction and related horizon information. It does not scan application tables or modify transactions. Privilege-masked session fields remain redacted/UNKNOWN and must not be read as proof that no holder exists.

Prepared transactions on the primary are explicitly `not_applicable` from a standby. Transaction age follows server capabilities; V9 may use 64-bit xid, so do not truncate it or infer age using V8's 32-bit range. No rollback, commit-prepared or other remediation is run.

---

## 4. Reading the output & dual-version validation matrix

Distinguish active transactions from prepared, unfinished 2PC. The oldest xid/xmin is a clue to what may hold back vacuum; inspect owner, database, age and transaction identity, then compare slot and session state. No visible row does not prove full privileges.

| Environment | Validation | Notes |
|---|---|---|
| KES V8 | `L1/L2_only` | Barn live acceptance pending |
| KES V9 | `L1/L2_only` | Barn live acceptance pending; 64-bit xid is capability-aware |
| Standby / prepared portion | `not_applicable` | Primary 2PC is not visible on the standby |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Long transaction holds xmin | `kbdiag session <pid>` to inspect the session and waits |
| Prepared transaction is old | Record its GID/owner/database and confirm disposition with its owner |
| Freeze horizon is held back | `kbdiag slots`, then investigate old transactions and hot_standby_feedback |
| Standby reports 2PC not_applicable | Run `kbdiag txn` on the primary |
