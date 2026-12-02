---
title: "lock"
description: "查看锁等待、阻塞树与 DDL 队列前置者。"
weight: 40
aliases: ["/docs/reference/locks/"]
---

定位持锁源头、等待队列以及被挡住但正阻断后续读写的 DDL 前置请求。

## 常用命令

```bash
kbdiag lock                             # 阻塞者与等待队列汇总
kbdiag lock --tree                      # 完整阻塞树与 DDL 队列前置者
kbdiag lock 91815                       # 聚焦与 PID 91815 相连的阻塞链
kbdiag lock --table public.orders       # 按表过滤相关阻塞链
kbdiag lock --tree --limit 100          # 调整等待行数上限（0 表示不限制）
```

- `--lock-wait-warn <秒>` 调整等锁告警阈值（默认 `10` 秒）。
- 使用 `lock <pid>` 或 `--table` 时，顶部 `[GLOBAL FINDINGS]` 反映全局告警，`[BLOCKERS]`、`[WAITING]` 和 `[NEXT]` 只保留关联链。

## 输出示例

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

- **`[root holder]` / `[DDL queue predecessor]`**：前者标出链路最顶端的直接持锁者，后者标出正在排队但已挡住后续请求的 `AccessExclusiveLock`。
- **估算等锁与权限限制**：无 `sys_locks.waitstart` 的版本（如 KES V8R6）显示 `<=Ns (est.)` 上界估算值；非监控账号看不到他人等锁时长时返回 `UNKNOWN`（退出码 `3`）。

## 告警规则与下一步

| 现象 / 触发条件 | 级别 | 下一步 |
|---|---|---|
| 等锁超过 `10s`（`--lock-wait-warn`） | `WARN` | `kbdiag session <源头PID>`、`kbdiag lock --tree` |
| 被未提交的两阶段事务（`2PC`）阻塞 | `WARN` | `kbdiag txn` |
| 等待 PID 超 50 个预算（`[partial]`） | 提示 | 用 `kbdiag lock <pid>` 或 `--table <表名>` 缩小排查范围 |
