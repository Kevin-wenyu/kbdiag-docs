---
title: "排查锁等待"
description: "查找持锁者、排队 DDL 前驱与事务负责人。"
weight: 10
---

## 找到阻塞链

先用 `lock --tree` 看关系，再按 PID 或表聚焦。排队的 DDL 即使尚未拿到目标锁，也可能挡住后续查询；直接阻塞者不一定是根持锁者。

```bash
kbdiag lock --tree
kbdiag lock 28415
kbdiag lock --table kb_s1.blocked
kbdiag session 28415
kbdiag txn
```
这些 PID 和对象名来自 11 月 29 日 V8 实验室采集，实际使用请替换为当前证据。多次调用之间快照可能变化。PID/表过滤聚焦展示链，全局 findings 仍可能覆盖已采集的全部锁；跨库锁 OID 不会被解析成当前库的同号表。

## 核对事务负责人

`session <pid>` 展示身份、当前/最后 SQL、状态和事务年龄。`idle in transaction` 表示事务打开，不足以证明它阻塞他人。核对持有/请求锁，再用 `txn` 看旧事务和 prepared 事务；发起会话消失后，prepared 事务仍可能持锁。

## 操作前验证

保留的 S1 采集在 V8 记录持锁者 28415 和排队 DDL 28438，V9 有独立采集，准确范围见卡中矩阵。备库 smoke 不等于备库阻塞注入。普通用户字段可能遮蔽，看不见链不能证明没有阻塞。

与事务负责人确认后，再决定提交、回滚或取消。kbdiag 不终止会话，也不执行这些操作。

[锁证据与矩阵]({{< relref "/docs/reference/lock" >}}) · [会话证据]({{< relref "/docs/reference/session" >}}) · [事务视界]({{< relref "/docs/reference/txn" >}})
