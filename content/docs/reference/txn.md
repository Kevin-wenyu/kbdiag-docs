---
title: "txn: open transactions, 2PC and XID horizons"
linkTitle: "txn"
description: "Inspect open transactions, prepared 2PC transactions, and oldest xmin/xid vacuum horizon holders."
weight: 50
---

Identify long-running transactions, unfinished two-phase commits (`2PC`), and the session, `2PC`, or replication slot holding back the vacuum horizon. Read-only: never commits, rolls back, or cancels transactions.

## Usage

```bash
kbdiag txn                              # open txns, 2PCs, and oldest horizon holder
kbdiag txn --xid=9007199254740993       # drill down one XID (owner vs horizon_reference)
kbdiag txn --gid='app_tx_01'            # drill down one prepared 2PC by exact raw GID
kbdiag txn --xact-warn 600 --prepared-warn 600
kbdiag txn --limit 20                   # display cap (0 for all; rules judge all)
kbdiag txn --json                       # raw 64-bit XID strings (txn.target) and raw 2PC GIDs
```

## Key Options

| Option | Effect |
|---|---|
| `--xid <uint64>` | Drill down into one positive uint64 transaction ID, separating actual owners (`backend_xid`, `2PC`) from snapshot/slot horizon references |
| `--gid <string>` | Drill down into one prepared (`2PC`) transaction by exact untrimmed GID |
| `--xact-warn <sec>` | WARN age threshold for open transactions (default `300`s) |
| `--prepared-warn <sec>` | WARN age threshold for prepared `2PC` transactions (default `900`s) |
| `--limit <N>` | Max open-transaction rows rendered (`0` unlimited; prepared `2PC` rows remain unlimited and verdict evaluates all rows) |
| `--json` | Emit structured JSON (`txn.target`, `session.activity`, `txn.prepared`, `slot.list`, raw GIDs and string 64-bit XIDs) |

## Verdict & Reading Output

- **`WARN` (`exit=1`)**: `txn.long`, `txn.prepared`, or confirmed blocking waits involving the target transaction.
- **`UNKNOWN` (`exit=3`)**: `session.activity` unavailable/masked, missing probes, target not found (`txn.not_found`), `--gid` run on a standby (`txn.prepared = not_applicable`), or `blocked_by=[0]` ambiguity when multiple concurrent `2PC`s are active (never blindly misattributed).
- **Usage error (`exit=64`)**: `--xid` and `--gid` together, `--xid <= 0`/non-decimal, or empty `--gid=""`.
- **Owner vs horizon isolation**: Sessions or slots holding only `backend_xmin` / `slot.xmin` / `catalog_xmin` are reported cleanly as `horizon_reference` without inheriting that session's own `xact_age_s` or SQL as the target's fault. On standbys, check `2PC` on the primary and never commit/roll back without consulting the coordinator.

## Example (KES V9 Primary, `--xact-warn 1 --prepared-warn 1`, `COLUMNS=80`)

```text
txn  WARN  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    2026-12-02T15:14:41Z)

[WARN] txn.long  session 92181 has had a transaction open for 2s, now idle in
  transaction
  verify: kbdiag session 92181  # what it is running, which locks it holds,
    whether it blocks anyone

[WARN] txn.prepared  two-phase transaction kbdiag_txn_2pc_day3 prepared 1s ago
  and not finished, holding back the vacuum horizon
  verify: kbdiag txn --json  # check the 2PC coordinator in database test for
    the intended outcome before COMMIT PREPARED or ROLLBACK PREPARED

[OVERVIEW]
  oldest observed xid/xmin : 6641
  +- horizon holder : slot repmgr_slot_2 xmin

[OPEN TRANSACTIONS]
  open : 2 | hidden/untracked without visible xid : 0
  +- PID 92181 | idle in transaction | xact 2s
     > xid=6681 xmin=- | system/test
     > UPDATE public.kb_txn_day3 SET val='held' WHERE id=1;
  +- PID 92179 | idle in transaction | xact 2s
     > xid=- xmin=6681 | system/test
     > SELECT count(*) FROM public.kb_txn_day3;

[PREPARED TRANSACTIONS]
  prepared : 1
  Check the 2PC coordinator before deciding to commit or roll back.
  +- 2PC | xid 6682 | age 1s
     > gid=kbdiag_txn_2pc_day3 | system/test

[NEXT]
  - inspect horizon/transaction: kbdiag session 92181
  - inspect slot horizon: kbdiag slots
  - check 2PC coordinator before commit/rollback: kbdiag txn --json
```

## Related Commands

- [`kbdiag session`]({{< relref "/docs/reference/session" >}}) — inspect a long transaction PID's current SQL and held locks
- [`kbdiag slots`]({{< relref "/docs/reference/slots" >}}) — inspect replication slots retaining `xmin` or `catalog_xmin`
- [`kbdiag vacuum`]({{< relref "/docs/reference/vacuum" >}}) / [`kbdiag freeze`]({{< relref "/docs/reference/freeze" >}}) — measure dead-tuple accumulation and XID age impact
