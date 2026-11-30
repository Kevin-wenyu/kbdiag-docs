---
title: "Investigate lock waits"
description: "Find blockers, queued DDL predecessors and the transaction owner."
weight: 10
---

## Find the chain

Use `lock --tree` to see relationships before focusing on a PID or table. A queued DDL request can delay later queries before it holds its requested lock. A direct blocker is not always the root holder.

```bash
kbdiag lock --tree
kbdiag lock 28415
kbdiag lock --table kb_s1.blocked
kbdiag session 28415
kbdiag txn
```
These PIDs and object names come from the November 29 V8 lab capture; substitute the current evidence. A snapshot may change between calls. PID/table filters focus the displayed chain while global findings can still cover all collected locks. Cross-database lock OIDs are not resolved as current-database tables.

## Inspect the owner

`session <pid>` shows identity, current/last SQL, state and transaction age. `idle in transaction` is an open transaction, not proof that it blocks anyone. Confirm held/requested locks and inspect `txn` for old or prepared transactions. A prepared transaction can hold locks after its originating session disappears.

## Verify before acting

The retained S1 captures show holder 28415 and queued DDL 28438 on V8; V9 has its own independent capture. See exact matrices in the cards. Standby smoke is not a standby blocking injection. Ordinary-user visibility may be masked and a missing chain is not proof of no blocking.

Coordinate with the transaction owner before deciding on commit, rollback or cancellation. kbdiag does not terminate sessions or run those operations.

[Lock evidence and matrix]({{< relref "/docs/reference/lock" >}}) · [Session evidence]({{< relref "/docs/reference/session" >}}) · [Transaction horizons]({{< relref "/docs/reference/txn" >}})
