---
title: "排查慢 SQL"
description: "区分瞬时等待、累计计数与实时查询身份。"
weight: 10
---

## 区分此刻与累计

`session waits` 描述当前等待，`session` 找到活动 PID。`sql top` 排名来自累计负载，不证明语句此刻正在变慢；下结论前核对重置窗口、调用量和 mean/max/total。

```bash
kbdiag session waits
kbdiag session
kbdiag sql top --by=time
kbdiag sql top --by=calls --sql-db=test --sql-user=system
kbdiag sql show --id=-7832994552598117597 --sql-db=test --sql-user=system
kbdiag session 35128
```
上述 queryid 和 PID 来自 11 月 29 日 V9 示例，不是跨环境通用标识。queryid 为带符号 int64，可为负数，使用 `--id=<negative>` 避免解析歧义。`--sql-db`、`--sql-user` 过滤统计，`-d`、`-U` 选择连接。

## 核对身份与能力

保留 `(dbid, userid, queryid)`，同一 queryid 在不同用户/库之间不能合并。V9 实采通过 activity queryid 关联到实时 PID 35128；V8 缺少该能力，明确显示 unavailable。能力缺失不等于没有活动会话，SQL 文本相同也不等于身份匹配。

## 沿瓶颈深钻

Lock 等待继续用 `lock --tree`，长维护阶段看 `progress`；临时块/I/O 计数结合负载与存储证据解释。语句统计缺失或关闭表示 UNKNOWN/unavailable，不能解释为健康的空负载。S6 实验曾临时开启统计并恢复，诊断命令本身不启用扩展或 tracking。

kbdiag 不自动执行 EXPLAIN。请在获准环境人工获取计划，与应用负责人共同决定变更。

[SQL 采集与矩阵]({{< relref "/docs/reference/sql" >}}) · [会话详情]({{< relref "/docs/reference/session" >}})
