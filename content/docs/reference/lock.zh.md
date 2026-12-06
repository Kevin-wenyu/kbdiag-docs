---
title: "lock：锁阻塞链与 DDL 队列诊断"
linkTitle: "lock"
description: "查看锁等待、阻塞树与 DDL 队列前置者。"
weight: 40
aliases: ["/docs/reference/locks/"]
---

定位持锁源头、等待队列以及被挡住但正阻断后续读写的 DDL 前置请求。只读安全：不中断持锁会话，也不释放任何锁。

## 用法

```bash
kbdiag lock                       # 阻塞者与等待队列汇总
kbdiag lock --tree                # 阻塞层级树与 DDL 前置请求
kbdiag lock 91815                 # 聚焦展示与 PID 91815 相连的链
kbdiag lock --table public.orders # 聚焦展示涉及目标表的阻塞链
kbdiag lock --tree --limit 100    # 调整等待行展示上限（0 不限制）
```

## 常用参数

| 参数 | 说明 |
|---|---|
| `--tree` | 输出阻塞层级树并标出 `[DDL queue predecessor]` |
| `--table <name>` | 按表筛选展示的阻塞链（仅解析当前库或共享对象名） |
| `--lock-wait-warn <秒>` | 触发 `WARN` 的等锁阈值（默认 `10` 秒） |
| `--limit <N>` | 限制展示等待行数（`0` 不限）；全局阻塞关系采集上限为 50 个等待 PID |

## 判定与输出解读

- **`WARN`（`exit=1`）**：等锁时长达到 `--lock-wait-warn`（默认 `10` 秒），包括被未提交两阶段提交（`2PC`）长期阻塞的场景。
- **`UNKNOWN`（`exit=3`）**：非监控账号看不到他人等锁时长时返回 `UNKNOWN`；注意 `lock <pid>` 与 `--table` 仅在采集后筛选输出与 `[NEXT]`，`[GLOBAL FINDINGS]` 仍按全实例判定，且不突破全局 50 等待 PID 的采边上限。`lock --tree` 中未采边节点（`BlockedBy == nil`）会明确标为 `[blocker unprobed]`（若自身还挡住下游等待者则标 `[root holder; blocker unprobed]`），严格区分于快照已采但无阻塞者的 `[no visible blocker at snapshot]`。
- **V8R6 与 V9 差异**：无 `sys_locks.waitstart` 的版本按 `state_change` 显示上界估算 `<=Ns (est.)`。

## 实测示例（KES V9 主库，通过 `--lock-wait-warn 1 --tree` 触发，80 列）

```text
locks  WARN  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, db=test,
    2026-12-02T14:56:23Z)

[WARN] lock.waiting  session 91817 has waited 2s for AccessExclusiveLock on
  public.kb_lock_day3, blocked by 91815

[WARN] lock.waiting  session 91819 has waited 2s for AccessShareLock on
  public.kb_lock_day3, blocked by 91817

[OVERVIEW]
  waiting : 2 sessions, 2 lock requests

[BLOCKING TREE]
  +- PID 91815 [root holder]
     > public.kb_lock_day3 RowShareLock
     > user=system app=kbdiag_lock_holder
     > SQL: SELECT * FROM public.kb_lock_day3 WHERE id=1 FOR UPDATE;
  | +- PID 91817 [DDL queue predecessor]
        > queued ahead for public.kb_lock_day3 AccessExclusiveLock
        > user=system app=kbdiag_lock_ddl
        > SQL: ALTER TABLE public.kb_lock_day3 ADD COLUMN extra int;
  | | +- PID 91819

[WAITING]
  +- PID 91817 | waited 2s | by 91815
     > AccessExclusiveLock | public.kb_lock_day3
  +- PID 91819 | waited 2s | by 91817
     > AccessShareLock | public.kb_lock_day3
     > user=system app=kbdiag_lock_reader
     > SQL: SELECT * FROM public.kb_lock_day3;

[NEXT]
  - inspect blocker: kbdiag session 91815
  - inspect blocker: kbdiag session 91817
```

## 关联命令

- [`kbdiag session`]({{< relref "/docs/reference/session" >}}) — 钻取根持锁 PID 的事务状态与完整 SQL
- [`kbdiag txn`]({{< relref "/docs/reference/txn" >}}) — 排查未完成 `2PC` 或超长事务持锁源头
- [`kbdiag progress`]({{< relref "/docs/reference/progress" >}}) — 排查 `CREATE INDEX CONCURRENTLY` 等待旧快照情况
