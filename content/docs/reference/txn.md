---
title: "txn: transactions and xmin horizon"
description: "Find long transactions, prepared transactions and clues to the oldest xmin holder."
weight: 200
---

> **Evidence baseline**: Command smoke tests ran on barn KES V8/V9 primaries and standbys; section 4 lists exact builds, tested paths and untested branches. Only listed paths are marked `passed`; untested scenarios remain `L1/L2_only` or `not_applicable`.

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

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; Live `txn` passed (exit 0); no prepared transaction or extreme horizon case was injected (`L1/L2_only`). |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Live `txn` passed (exit 0); the prepared-transaction probe was `not_applicable` on standby. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; Live `txn` passed (exit 0); 8-byte xid capability was identified, but a wraparound edge case was not injected (`L1/L2_only`). |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Live `txn` passed (exit 0); the prepared-transaction probe was `not_applicable` on standby; 8-byte xid edge cases remain `L1/L2_only`. |
| Standby / prepared portion | `not_applicable` | Primary 2PC rows are not visible on a standby; this probe status was observed live. |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Long transaction holds xmin | `kbdiag session <pid>` to inspect the session and waits |
| Prepared transaction is old | Record its GID/owner/database and confirm disposition with its owner |
| Freeze horizon is held back | `kbdiag slots`, then investigate old transactions and hot_standby_feedback |
| Standby reports 2PC not_applicable | Run `kbdiag txn` on the primary |
