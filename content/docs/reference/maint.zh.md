---
title: "maint：维护总览、vacuum 与 freeze"
description: "检查 autovacuum、表级维护线索和数据库级事务号年龄。"
weight: 190
---

> **证据基线**：已在 barn 的 KES V8/V9 主备节点完成命令 smoke test；精确 build、实测范围和未覆盖分支见第 4 节。仅将明确列出的命令路径标为 `passed`；未覆盖场景仍为 `L1/L2_only` 或 `not_applicable`。

---

## 1. 什么时候敲它（场景与边界）

`kbdiag maint` 汇总维护风险；`maint vacuum` 检查当前库表级死元组、autovacuum 触发线和运行中 vacuum；`maint freeze` 检查各数据库事务号年龄及冻结阈值。两者范围不同：vacuum 可按 schema 过滤表，freeze 年龄是实例内数据库级概览。

命令只诊断，不会自动执行 VACUUM 或冻结。年龄/死元组是需要核对的信号，不能单独证明膨胀或根因。

---

## 2. 高频用法（直接复制）

```bash
kbdiag maint
kbdiag maint vacuum
kbdiag maint vacuum --schema app --schema public
kbdiag maint vacuum --limit 20
kbdiag maint freeze
```

`--schema` 可重复用于表级 vacuum 检查。freeze 是数据库级检查，不用 schema 限定；`--limit` 控制展示，不应误认为只检查了这些数据库。

---

## 3. 背后执行的 SQL 与生产影响

vacuum 读取当前库统计、表选项、维护设置及 progress 视图；统计是节点本地的，备库上相关数据会标为 `not_applicable`。schema 过滤应用于表级检查。

freeze 跨数据库读取数据库级 freeze age 与服务器阈值，不等价于逐 schema/表检查。V9 的事务号可能为 64 位；工具按服务端探测能力处理，不应按 V8 的 32 位范围推断 V9 回卷年龄。全程只读，不会发起维护操作。

---

## 4. 输出怎么看与双版本验证矩阵

vacuum 触发线基于 threshold、scale factor 和估算行数，表选项可覆盖默认值；过线且 autovacuum 开启只是 due，不代表它已失效。freeze 将数据库 age 与服务器停止/冻结阈值对照；遇到高龄还需查旧事务、prepared 事务和复制槽 xmin。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; 实机 `maint`、`maint vacuum`、`maint freeze` 通过（exit 0）；未触发阈值/接近回卷边界场景（`L1/L2_only`）。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 实机 `maint`、`maint vacuum`、`maint freeze` 通过（exit 0）；备库 vacuum/autovacuum 本地统计为 `not_applicable`。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; 实机 `maint`、`maint vacuum`、`maint freeze` 通过（exit 0）；识别到 8 字节 xid 能力，但未注入接近回卷边界场景（`L1/L2_only`）。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 实机 `maint`、`maint vacuum`、`maint freeze` 通过（exit 0）；备库 vacuum/autovacuum 统计为 `not_applicable`；8 字节 xid 边界仍为 `L1/L2_only`。 |

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 表超过 autovacuum 触发线 | 检查表级 reloptions、全局设置和 vacuum progress |
| autovacuum 被禁用 | 核实是否为有意配置，并评估恢复窗口；不要让工具自动修改 |
| 数据库 freeze age 接近阈值 | `kbdiag txn`、`kbdiag slots` 查找持有 xmin 的事务/槽 |
| 备库维护统计不可用 | 到主库运行表级 vacuum 诊断 |
