---
title: "session：单个会话钻取"
description: "查看一个 PID 的 SQL、等待事件、锁与执行进度。"
weight: 20
---

> **证据基线**：已在 barn 的 KES V8/V9 主备节点完成命令 smoke test；精确 build、实测范围和未覆盖分支见第 4 节。仅将明确列出的命令路径标为 `passed`；未覆盖场景仍为 `L1/L2_only` 或 `not_applicable`。

---

## 1. 什么时候敲它（场景与边界）

从 `sessions` 或 `locks` 找到可疑 PID 后，用 `session <pid>` 查看该会话快照：身份、当前/最后 SQL、等待、持有/等待的锁，以及适用时的执行进度。它只观察当前状态，不会取消会话或执行 SQL。

等待分布用 `kbdiag waits`；正在运行的操作阶段用 `kbdiag progress`；锁树用 `kbdiag lock --tree`；xmin 视界用 `kbdiag txn`。快照会变化，PID 也可能在再次采集前结束。

---

## 2. 高频用法（直接复制）

```bash
kbdiag session 12345
kbdiag session 12345 --json
kbdiag waits
kbdiag progress
```

`session` 需要 PID；其余两条是实例级视图。使用全局连接参数（如 `-h`、`-p`、`-U`、`-d`）连接目标实例。

---

## 3. 背后执行的 SQL 与生产影响

命令读取会话活动、锁与可用的进度视图，不扫描业务表、不执行会话 SQL。诊断连接为只读并受命令预算约束；权限不足时敏感列会遮蔽，不能把 `?` 当作空值。`--debug` 可查看 SQL 模板和采集元数据。

等待和 progress 是不同视图，进度仅在对应操作正在运行且服务端提供相关行时出现。命令不会因看到慢 SQL 而自动运行 `EXPLAIN`。

---

## 4. 输出怎么看与双版本验证矩阵

先核对 PID、用户/数据库、状态和语句，再看等待事件、锁及 progress 阶段。`idle in transaction` 表示事务仍开着但会话当前空闲；是否阻塞别人要看锁信息，是否压住 xmin 要继续查 `txn`。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; 实机 `session`、`session waits`、`session progress` 通过（exit 0）。权限抽查：`system` 是 `sys_monitor` 成员且无 redaction；`kbdiag_ro` 非成员，会话敏感字段被遮蔽。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 实机 `session`、`session waits`、`session progress` 通过（exit 0）；未注入特殊 blocker 场景（`L1/L2_only`）。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; 实机 `session`、`session waits`、`session progress` 通过（exit 0）。权限抽查：`system` 是 `sys_monitor` 成员且无 redaction；`kbdiag_ro` 非成员，会话敏感字段被遮蔽。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 实机 `session`、`session waits`、`session progress` 通过（exit 0）；未注入特殊 blocker 场景（`L1/L2_only`）。 |

---

## 5. 看到异常下一步做什么

| 观察到的信号 | 下一步 |
|---|---|
| 会话在等锁 | `kbdiag lock --tree` 查看完整阻塞链 |
| 等待集中于某类事件 | `kbdiag waits` 查看等待分布 |
| 操作有阶段进度 | `kbdiag progress` 查看阶段与剩余工作 |
| 长事务或旧 xmin | `kbdiag txn` 检查活动和 prepared 事务 |
