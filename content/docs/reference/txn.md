---
title: "txn: transactions and xmin horizon"
description: "Find long transactions, prepared transactions and clues to the oldest xmin holder."
weight: 200
---

> **Live evidence (2026-11-29)**: V8/V9 real S1–S6, S8 and S9 fault injection and controlled stress completed; S7 permissions/compatibility were separately verified read-only. Section 4 is node-specific: primary injections are not credited to standbys. Excerpts preserve actual PIDs/counters, with sensitive values sanitized; snapshot values are not fixed thresholds.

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
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S2: real long transaction + PREPARE TRANSACTION; both WARN/1 with explicit 1-second test thresholds; holder PID/xmin observed; rollback/cleanup OK/0. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; S2: txn OK/0 and prepared probe not_applicable; primary 2PC cannot be inspected here. Final clean txn verified. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S2: real long transaction + PREPARE TRANSACTION; both WARN/1 with explicit 1-second test thresholds; holder PID/xmin observed; rollback/cleanup OK/0. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; S2: txn OK/0 and prepared probe not_applicable; primary 2PC cannot be inspected here. Final clean txn verified. |
| Standby / prepared portion | `not_applicable` | Primary 2PC rows are not visible on a standby; this probe status was observed live. |


### 4.1 Real output examples and evidence scope

Sources are clean captures under local `/tmp/kbdiag-live-examples/v8/` and `v9/`, cross-checked with JSON and exit codes. Integrated code baseline: `ca116f2` (contains `a5ecce8` and `8ffcefb`). Excerpts select relevant sections; values are not invented and untested fault branches are not marked passed.

**V8 live excerpt** — `v8/s2-txn.txt`, code `a5ecce8`.

```text
txn  WARN  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, 2026-11-29T15:36:05Z)

[WARN] txn.long  session 32072 has had a transaction open for 4s, now idle in transaction
  verify: kbdiag session 32072  # what it is running, which locks it holds, whether it blocks anyone

[WARN] txn.prepared  two-phase transaction kbdiag_s2 prepared 2s ago and not finished, holding back the vacuum horizon
  fix: ROLLBACK PREPARED 'kbdiag_s2'  # check with the application whether to commit (COMMIT PREPARED) or roll back; run it connected to database test, outside a transaction block

[OVERVIEW]
  oldest observed xid/xmin : 1681
  +- horizon holder : 2PC kbdiag_s2
  +- horizon holder : backend PID 32072 xmin
  incomplete : slot.list not collected
  > an older horizon holder may exist

[OPEN TRANSACTIONS]
  open : 1 | hidden/untracked without visible xid : 0
  +- PID 32072 | idle in transaction | xact 4s
     > xid=- xmin=1681 | system/test
     > SELECT count(*) FROM sys_class;

[PREPARED TRANSACTIONS]
  prepared : 1
  +- 2PC | xid 1681 | age 2s
     > gid=kbdiag_s2 | system/test

[NEXT]
  - inspect horizon/transaction: kbdiag session 32072
  - verify 2PC owner and outcome: kbdiag txn --json
  - inspect lock impact: kbdiag lock --tree
```

**V9 live excerpt** — `v9/s2-txn.txt`, code `8ffcefb`.

```text
txn  WARN  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, 2026-11-29T15:34:49Z)

[WARN] txn.long  session 32153 has had a transaction open for 5s, now idle in transaction
  verify: kbdiag session 32153  # what it is running, which locks it holds, whether it blocks anyone

[WARN] txn.prepared  two-phase transaction kbdiag_s2 prepared 3s ago and not finished, holding back the vacuum horizon
  fix: ROLLBACK PREPARED 'kbdiag_s2'  # check with the application whether to commit (COMMIT PREPARED) or roll back; run it connected to database test, outside a transaction block

[OVERVIEW]
  oldest observed xid/xmin : 2190
  +- horizon holder : backend PID 32153 xid
  +- horizon holder : backend PID 32153 xmin
  incomplete : slot.list not collected
  > an older horizon holder may exist

[OPEN TRANSACTIONS]
  open : 1 | hidden/untracked without visible xid : 0
  +- PID 32153 | idle in transaction | xact 5s
     > xid=2190 xmin=2190 | system/test
     > select * from kb_s1.tx;

[PREPARED TRANSACTIONS]
  prepared : 1
  +- 2PC | xid 2191 | age 3s
     > gid=kbdiag_s2 | system/test

[NEXT]
  - inspect horizon/transaction: kbdiag session 32153
  - verify 2PC owner and outcome: kbdiag txn --json
  - inspect lock impact: kbdiag lock --tree
```

**V9 live excerpt** — `v9/s2-standby.txt`, code `8ffcefb`.

```text
[PREPARED TRANSACTIONS]
  txn.prepared: not_applicable
  > a standby cannot see the primary's two-phase transactions: run kbdiag txn on the primary
```

The lab used 2c4g VMs and four paced clients for 28 seconds. No disk filling, connection saturation, large lock storm, long soak, live wraparound or expiry fault was attempted. These paths remain not_run or L1/L2_only; system-account injection does not replace the separate S7 permission matrix.

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Long transaction holds xmin | `kbdiag session <pid>` to inspect the session and waits |
| Prepared transaction is old | Record its GID/owner/database and confirm disposition with its owner |
| Freeze horizon is held back | `kbdiag slots`, then investigate old transactions and hot_standby_feedback |
| Standby reports 2PC not_applicable | Run `kbdiag txn` on the primary |
