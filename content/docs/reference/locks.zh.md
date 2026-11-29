---
title: "lock：阻塞树与 DDL 队列"
description: "查看锁等待、阻塞树和 DDL 队列前置者。"
weight: 30
---

> **证据基线**：命令行为以 2.0 代码为准；V8/V9 barn 实机验收尚未完成，当前验证级别为 **L1/L2_only**。示例用于说明用法，不表示实机已通过。

---

## 1. 什么时候敲它（场景与边界）

当业务请求排队、DDL 等待或会话显示 `Lock` 等待时，使用 `kbdiag lock` 找等待者与阻塞者；`--tree` 展开关系，`lock <pid>` 钻取某会话相关锁。队列里更早的 DDL 请求可能挡住后续请求，即使它尚未直接持锁，因此要检查队列前置者。

本命令提供诊断证据，不会终止会话、杀锁或自动执行 DDL。单会话详情见 `kbdiag session <pid>`，prepared transaction 见 `kbdiag txn`。

---

## 2. 高频用法（直接复制）

```bash
kbdiag lock
kbdiag lock --tree
kbdiag lock 12345
kbdiag lock --tree --limit 100
```

使用全局连接参数连接目标实例。`--tree` 展示阻塞层级；有限 `--limit` 控制显示量，不应将截断结果误认为全量阻塞关系。

---

## 3. 背后执行的 SQL 与生产影响

命令只读锁和活动会话视图，使用单条诊断连接，不扫描业务表，也不请求锁管理操作。排队分析需要区分直接持锁者、等待者以及更早的队列请求；不同锁模式的兼容关系决定实际阻塞链。

权限或采集能力不足时，报告会标记遮蔽/缺失证据。`--debug` 可检查 SQL 模板、采集状态与耗时；不会对数据库做自动修复。

---

## 4. 输出怎么看与双版本验证矩阵

从树的根部找直接 blocker，再沿 waiter 分支看影响范围。若 DDL waiter 排在队列中较早位置，继续查它前面的请求；“当前没有持锁者”不等于后续请求不会被队列顺序挡住。`lock <pid>` 可补充该 PID 的局部锁信息。

| 环境 | 验证状态 | 说明 |
|---|---|---|
| KES V8 | `L1/L2_only` | 尚无本任务对应的 barn 实机验收结果 |
| KES V9 | `L1/L2_only` | 尚无本任务对应的 barn 实机验收结果 |

---

## 5. 看到异常下一步做什么

| 观察到的信号 | 下一步 |
|---|---|
| 多层阻塞 | `kbdiag lock --tree` 核对完整链路，再用 `kbdiag session <pid>` 查看会话 |
| DDL 排队 | 找出队首之前的等待请求与其 blocker；先确认维护窗口和业务影响 |
| blocker 是 prepared transaction | `kbdiag txn` 查看 gid 与持续时间 |
| 需要判断事务视界影响 | `kbdiag txn` 检查旧事务和 xmin |
