---
title: "sql：累计统计与单条画像"
description: "按累计资源消耗筛选 SQL，并按有符号 queryid 查询画像。"
weight: 175
---

> **证据基线**：已在 barn 的 KES V8/V9 主备节点完成命令 smoke test；精确 build、实测范围和未覆盖分支见第 4 节。仅将明确列出的命令路径标为 `passed`；未覆盖场景仍为 `L1/L2_only` 或 `not_applicable`。

---

## 1. 什么时候敲它（场景与边界）

用 `kbdiag sql top` 找累计调用、耗时、I/O 或临时块突出的语句，再用 `kbdiag sql show --id=<int64>` 查看某个 queryid 的累计画像。queryid 是有符号 64 位整数，可能为负数。

统计按 `(dbid, userid, queryid)` 保留身份。相同 queryid 在不同数据库/用户下会分别显示，不会盲目合并。统计累计到统计重置，重置时间可能未知；不代表当前瞬时负载。

---

## 2. 高频用法（直接复制）

```bash
kbdiag sql top --by=time
kbdiag sql top --by=calls --sql-db=appdb --sql-user=reader --limit=20
kbdiag sql top --by=io
kbdiag sql show --id=-1234567890123456789
kbdiag sql show --id=123 --sql-db=appdb --sql-user=reader
```

`--by` 可按 time、mean、calls、io、temp 排序；`--sql-db` 与 `--sql-user` 是统计数据过滤器，与连接参数 `-d`、`-U` 不同。`show` 可用同样过滤器区分同 queryid 的身份。

---

## 3. 背后执行的 SQL 与生产影响

读取当前数据库安装的 `sys_stat_statements` 视图及必要的活动会话视图；不扫描业务表、不执行语句，也**绝不自动在线 EXPLAIN**。`--debug` 可查看查询模板、变体、行数与耗时。

只有能力探测确认 `sys_stat_activity.queryid` 存在时才按 queryid 关联活动会话。V9 可在该能力存在时关联；V8 没有该列时明确显示 `unavailable`，不会用 SQL 文本相等来假装关联。查看执行计划需在获批环境由 DBA 手工执行。

---

## 4. 输出怎么看与双版本验证矩阵

`top` 是累计画像，不是某条语句当前正在运行的证明。`show` 中每个 `(dbid, userid, queryid)` 独立成组；活动会话列表是采样时刻的快照。查询文本可能因权限被遮蔽。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `not_applicable` | `KingbaseES V008R006C009B0014`; 四节点 `sys_stat_statements.track=none`；`sql`/`sql top` 按预期返回 UNKNOWN（exit 3）。没有 statement rows，故 `sql show --id` 为 `not_applicable`；活动 queryid 关联仍为 `L1/L2_only`。 |
| KES V8 standby | `not_applicable` | `KingbaseES V008R006C009B0014`; 四节点 `sys_stat_statements.track=none`；`sql`/`sql top` 按预期返回 UNKNOWN（exit 3）。没有 statement rows，故 `sql show --id` 为 `not_applicable`；活动 queryid 关联仍为 `L1/L2_only`。 |
| KES V9 primary | `not_applicable` | `KingbaseES V009R002C016`; 四节点 `sys_stat_statements.track=none`；`sql`/`sql top` 按预期返回 UNKNOWN（exit 3）。没有 statement rows，故 `sql show --id` 为 `not_applicable`；活动 queryid 关联仍为 `L1/L2_only`。 |
| KES V9 standby | `not_applicable` | `KingbaseES V009R002C016`; 四节点 `sys_stat_statements.track=none`；`sql`/`sql top` 按预期返回 UNKNOWN（exit 3）。没有 statement rows，故 `sql show --id` 为 `not_applicable`；活动 queryid 关联仍为 `L1/L2_only`。 |

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 累计耗时/调用突出 | 用 `sql show --id=<queryid>` 核对身份、计数和窗口 |
| 出现多个相同 queryid | 分别核对 dbid/userid，按库或用户过滤 |
| 当前有匹配活动会话 | 用 `kbdiag session <pid>` 检查等待和状态 |
| 需要执行计划 | 在获批环境由 DBA 手工 EXPLAIN；kbdiag 不自动执行 |
