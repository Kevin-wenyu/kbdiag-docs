---
title: "lock: blocker trees and DDL queues"
description: "Inspect lock waits, blocker trees and predecessors in DDL queues."
weight: 30
---

> **Evidence baseline**: Command smoke tests ran on barn KES V8/V9 primaries and standbys; section 4 lists exact builds, tested paths and untested branches. Only listed paths are marked `passed`; untested scenarios remain `L1/L2_only` or `not_applicable`.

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

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; Live `lock` and `lock --tree` passed (exit 0); a queued DDL predecessor chain was not induced (`L1/L2_only`). |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Live `lock` and `lock --tree` passed (exit 0); a queued DDL predecessor chain was not induced (`L1/L2_only`). |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; Live `lock` and `lock --tree` passed (exit 0); a queued DDL predecessor chain was not induced (`L1/L2_only`). |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Live `lock` and `lock --tree` passed (exit 0); a queued DDL predecessor chain was not induced (`L1/L2_only`). |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Multi-level blocking | Verify the full chain with `kbdiag lock --tree`, then inspect sessions with `kbdiag session <pid>` |
| DDL queued | Identify earlier requests and their blockers; confirm maintenance window and business impact first |
| Blocker is prepared | Use `kbdiag txn` to inspect its GID and age |
| Need xmin impact | Use `kbdiag txn` to inspect old transactions and xmin |
