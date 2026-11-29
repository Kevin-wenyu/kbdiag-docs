---
title: "session：单个会话钻取"
description: "查看一个 PID 的 SQL、等待事件、锁与执行进度。"
weight: 20
---

> **证据基线**：功能与字段以 2.0 代码为准；V8/V9 barn 实机验收尚未完成，当前验证级别为 **L1/L2_only**。以下命令示例用于说明操作，不代表已通过实机验证。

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

| 环境 | 验证状态 | 说明 |
|---|---|---|
| KES V8 | `L1/L2_only` | 尚无本任务对应的 barn 实机验收结果 |
| KES V9 | `L1/L2_only` | 尚无本任务对应的 barn 实机验收结果 |

---

## 5. 看到异常下一步做什么

| 观察到的信号 | 下一步 |
|---|---|
| 会话在等锁 | `kbdiag lock --tree` 查看完整阻塞链 |
| 等待集中于某类事件 | `kbdiag waits` 查看等待分布 |
| 操作有阶段进度 | `kbdiag progress` 查看阶段与剩余工作 |
| 长事务或旧 xmin | `kbdiag txn` 检查活动和 prepared 事务 |
