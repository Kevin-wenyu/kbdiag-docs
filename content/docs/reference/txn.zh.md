---
title: "txn：事务与 xmin 视界"
description: "找出长事务、prepared 事务及持有最老 xmin 的线索。"
weight: 200
---

> **证据基线**：2.0 代码与 L1/L2 测试；KES V8/V9 barn 实机验收待完成，均标 **L1/L2_only**。

---

## 1. 什么时候敲它（场景与边界）

当 vacuum 无法推进、表 freeze age 升高或有长事务告警时运行 `kbdiag txn`。它汇总当前活动事务和 prepared 2PC，并帮助识别最老 xid/xmin 视界持有者；长事务和 prepared 事务按阈值报 WARN，不自动回滚或提交。

备库看不到主库的 prepared 事务，该部分是 `not_applicable`，应到主库查询。视界线索需结合复制槽与会话核实，不能仅凭最老年龄断定根因。

---

## 2. 高频用法（直接复制）

```bash
kbdiag txn
kbdiag txn --xact-warn 600 --prepared-warn 600
kbdiag txn --json
```

`--xact-warn` 和 `--prepared-warn` 分别设置长事务及 prepared 事务告警秒数；`--limit` 限制显示行数，不会改变视界判断范围。

---

## 3. 背后执行的 SQL 与生产影响

只读活动会话、prepared transaction 及相关视界信息；不扫描业务表、不修改事务。受权限遮蔽的会话字段保持 redacted/UNKNOWN，不能当作没有持有者。

在备库，主库 prepared 事务明确为 `not_applicable`。事务号年龄遵循服务端版本能力；V9 可使用 64 位 xid，不能按 V8 32 位范围截断或推断。命令不执行 rollback、commit-prepared 或其他修复。

---

## 4. 输出怎么看与双版本验证矩阵

区分活动事务和已 prepare 但尚未结束的 2PC。最老 xid/xmin 是可能压住 vacuum horizon 的线索；检查 owner、database、年龄和 transaction 标识，并结合 replication slot、会话状态排查。没有可见记录不等于具备完整权限。

| 环境 | 验证状态 | 说明 |
|---|---|---|
| KES V8 | `L1/L2_only` | barn 实机验收待完成 |
| KES V9 | `L1/L2_only` | barn 实机验收待完成；64 位 xid 按能力处理 |
| standby / prepared 部分 | `not_applicable` | 主库 2PC 不会出现在备库视图 |

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 长事务持有 xmin | `kbdiag session <pid>` 检查会话和等待 |
| prepared 事务年龄过长 | 记录 gid/owner/database，联系事务所有者确认处置 |
| freeze horizon 被压住 | `kbdiag slots` 检查槽，再核对旧事务和 hot_standby_feedback |
| 备库显示 2PC not_applicable | 到主库运行 `kbdiag txn` |
