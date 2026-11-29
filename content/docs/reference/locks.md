---
title: "lock: blocker trees and DDL queues"
description: "Inspect lock waits, blocker trees and predecessors in DDL queues."
weight: 30
---

> **Evidence baseline**: Behavior follows 2.0 code. V8/V9 barn live acceptance is pending; the current validation level is **L1/L2_only**. Examples explain usage and do not claim a live pass.

---

## 1. When to run (scope & boundaries)

When requests queue, DDL waits, or a session reports a `Lock` wait, use `kbdiag lock` to find waiters and blockers. `--tree` expands relationships; `lock <pid>` drills into locks related to one session. An earlier queued DDL request can delay later requests even before it holds a lock, so inspect queue predecessors.

This command gathers evidence; it does not terminate sessions, kill locks or execute DDL automatically. Use `kbdiag session <pid>` for session details and `kbdiag txn` for prepared transactions.

---

## 2. Common recipes

```bash
kbdiag lock
kbdiag lock --tree
kbdiag lock 12345
kbdiag lock --tree --limit 100
```

Use global connection flags to reach the target instance. `--tree` displays blocker depth; a finite `--limit` controls output size, and truncated output must not be treated as the full blocking picture.

---

## 3. SQL executed & production impact

The command reads lock and activity views using one diagnostic connection. It does not scan application tables or request lock-management operations. Queue analysis distinguishes direct holders, waiters and earlier queued requests; lock-mode compatibility determines the actual chain.

When privileges or collection capabilities are missing, the report marks evidence as redacted or missing. `--debug` exposes SQL templates, collection status and timings; no automatic remediation runs.

---

## 4. Reading the output & dual-version validation matrix

Start at the tree root to identify a direct blocker, then follow waiter branches to understand impact. If a DDL waiter is early in the queue, inspect requests ahead of it; no current lock holder does not guarantee later requests are free from queue ordering. `lock <pid>` adds a local view of that session's locks.

| Environment | Validation | Notes |
|---|---|---|
| KES V8 | `L1/L2_only` | No barn live acceptance result for this task yet |
| KES V9 | `L1/L2_only` | No barn live acceptance result for this task yet |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Multi-level blocking | Verify the full chain with `kbdiag lock --tree`, then inspect sessions with `kbdiag session <pid>` |
| DDL queued | Identify earlier requests and their blockers; confirm maintenance window and business impact first |
| Blocker is prepared | Use `kbdiag txn` to inspect its GID and age |
| Need xmin impact | Use `kbdiag txn` to inspect old transactions and xmin |
