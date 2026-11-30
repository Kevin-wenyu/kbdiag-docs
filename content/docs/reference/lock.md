---
title: "lock: blocker trees and DDL queues"
description: "Inspect lock waits, blocker trees and predecessors in DDL queues."
weight: 40
aliases: ["/docs/reference/locks/"]
---

> Historical evidence retains original command names, operation IDs, PIDs and counters. Old routes inside captures are not current recipes; use section 2. JSON operation IDs remain compatible. Renaming a page does not upgrade untested branches to passed.

## 1. When to run (scope & boundaries)

When requests queue, DDL waits, or a session reports a `Lock` wait, use `kbdiag lock` to find waiters and blockers. `--tree` expands relationships; `lock <pid>` drills into locks related to one session. An earlier queued DDL request can delay later requests even before it holds a lock, so inspect queue predecessors.

This command gathers evidence; it does not terminate sessions, kill locks or execute DDL automatically. Use `kbdiag session <pid>` for session details and `kbdiag txn` for prepared transactions.

## 2. Common recipes

```bash
kbdiag lock
kbdiag lock --tree
kbdiag lock 12345
kbdiag lock --table app.orders
kbdiag lock --tree --limit 100
```

Use global connection flags to reach the target instance. `--tree` displays blocker depth; a finite `--limit` controls output size, and truncated output must not be treated as the full blocking picture.

## 3. SQL executed & production impact

The command reads lock and activity views using one diagnostic connection. It does not scan application tables or request lock-management operations. Queue analysis distinguishes direct holders, waiters and earlier queued requests; lock-mode compatibility determines the actual chain.

When privileges or collection capabilities are missing, the report marks evidence as redacted or missing. `--debug` exposes SQL templates, collection status and timings; no automatic remediation runs.

## 4. Reading the output & dual-version validation matrix

Start at the tree root to identify a direct blocker, then follow waiter branches to understand impact. If a DDL waiter is early in the queue, inspect requests ahead of it; no current lock holder does not guarantee later requests are free from queue ordering. `lock <pid>` adds a local view of that session's locks.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S1: real DDL predecessor and queued SELECTs, lock/PID/table/holder exits 1; restored 0. Original V8 queue capture is flat; merged no-PID tree routing smoke reverified. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Prior clean lock smoke retained; no standby DDL-chain injection. Large lock storms remain L1/L2_only. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S1: real DDL predecessor and queued SELECTs, lock/PID/table/holder exits 1; restored 0. Reverified nested tree, DDL predecessor and unrelated-chain display filter. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Prior clean lock smoke retained; no standby DDL-chain injection. Large lock storms remain L1/L2_only. |


### 4.1 Real output examples and evidence scope

Sources are clean captures under local `/tmp/kbdiag-live-examples/v8/` and `v9/`, cross-checked with JSON and exit codes. Integrated code baseline: `ca116f2` (contains `a5ecce8` and `8ffcefb`). Excerpts select relevant sections; values are not invented and untested fault branches are not marked passed.

**V8 live excerpt** — `v8/s1-tree.txt`, code `a5ecce8`.

```text
[OVERVIEW]
  waiting : 3 sessions, 3 lock requests

[BLOCKERS]
  +- PID 28438 | blocks 2 sessions
     > queued ahead for [DDL queue predecessor] kb_s1.blocked AccessExclusiveLock
  +- PID 28415 | blocks 1 sessions
     > kb_s1.blocked RowExclusiveLock

[WAITING]
  +- PID 28438 | waited 14s | by 28415
     > AccessExclusiveLock | kb_s1.blocked
  +- PID 28461 | waited 14s | by 28438
     > AccessShareLock | kb_s1.blocked
  +- PID 28484 | waited 13s | by 28438
     > AccessShareLock | kb_s1.blocked
```

**V9 live excerpt** — `v9/s1-tree.txt`, code `8ffcefb`.

```text
[OVERVIEW]
  waiting : 4 sessions, 4 lock requests

[BLOCKING TREE]
  +- PID 51515 [root holder]
     > kb_s1.lock_t AccessShareLock
  | +- PID 51627 [DDL queue predecessor]
     > queued ahead for [DDL queue predecessor] kb_s1.lock_t AccessExclusiveLock
  | | +- PID 51739
  | | +- PID 51851
  +- PID 51963 [root holder]
     > kb_s1.decoy AccessShareLock
  | +- PID 52075

[WAITING]
  +- PID 51627 | waited 23s | by 51515
     > AccessExclusiveLock | kb_s1.lock_t
  +- PID 51739 | waited 21s | by 51627
     > AccessShareLock | kb_s1.lock_t
  +- PID 51851 | waited 19s | by 51627
     > AccessShareLock | kb_s1.lock_t
  +- PID 52075 | waited 15s | by 51963
     > AccessExclusiveLock | kb_s1.decoy
```

The original V8 capture contains the real DDL queue but uses the older flat BLOCKERS layout: the no-PID flag-routing defect was subsequently fixed in 8ffcefb. The V9 capture shows the reverified nested tree. The merged binary also renders an empty BLOCKING TREE on V8. PID/table filters narrow the displayed chain; global findings and JSON retain the full evidence.

### Historical supplement: early manual sample

Original September 26 V8 lab excerpt; the legacy locks label is preserved and does not represent the current layout.

```text
locks  WARN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-09-26T19:41:41+08:00)

[WARN] lock.waiting  session 803890 has waited 14s for AccessShareLock on public.kbdiag_inj_lock, blocked by 803881
  verify: kbdiag session 803881  # what the blocking session is doing

blockers: 1
  pid     blocks  holds
  803881  1       public.kbdiag_inj_lock AccessExclusiveLock

waiting: 1
  pid     object                  wants            waited  blocked by
  803890  public.kbdiag_inj_lock  AccessShareLock  14s     803881
```

## 5. What to do next

| Signal | Next step |
|---|---|
| Multi-level blocking | Verify the full chain with `kbdiag lock --tree`, then inspect sessions with `kbdiag session <pid>` |
| DDL queued | Identify earlier requests and their blockers; confirm maintenance window and business impact first |
| Blocker is prepared | Use `kbdiag txn` to inspect its GID and age |
| Need xmin impact | Use `kbdiag txn` to inspect old transactions and xmin |
