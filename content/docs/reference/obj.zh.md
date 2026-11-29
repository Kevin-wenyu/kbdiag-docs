---
title: "obj：对象盘点与诊断"
description: "按 schema 盘点对象，并钻取表、索引和序列。"
weight: 180
---

> **证据基线**：已在 barn 的 KES V8/V9 主备节点完成命令 smoke test；精确 build、实测范围和未覆盖分支见第 4 节。仅将明确列出的命令路径标为 `passed`；未覆盖场景仍为 `L1/L2_only` 或 `not_applicable`。

---

## 1. 什么时候敲它（场景与边界）

从 `obj` / `obj summary` 查看当前数据库对象规模，再用 `obj table [name]`、`obj index [name]`、`obj seq [name]` 钻取。可重复指定 `--schema app --schema public`；`--all-schemas` 包含所有 schema，二者不可同时使用。

默认盘点不逐对象取精确大小、不主动加对象锁。`--exact` 会对有界对象调用大小函数，可能等待锁，必须使用有限的 `--exact-budget`。表诊断提供六类线索，不替代根因分析，也不会自动 DROP INDEX。

---

## 2. 高频用法（直接复制）

```bash
kbdiag obj
kbdiag obj summary --schema app --schema public
kbdiag obj summary --all-schemas
kbdiag obj summary --schema app --exact --exact-budget 20
kbdiag obj table orders
kbdiag obj index orders_pkey
kbdiag obj seq order_id_seq
```

可省略 `summary` 使用默认摘要入口。`--schema` 可重复；精确大小只处理预算允许的对象，检查输出中的 partial/skipped 信息。

---

## 3. 背后执行的 SQL 与生产影响

默认摘要/list 读取系统目录和统计视图，不对每个对象调用大小函数，避免为精确尺寸逐表取得锁。`--exact` 会调用关系大小函数并可能等待锁，因此应先评估窗口并限制预算。

`obj table` 给出六类诊断线索：大小及 heap/index/TOAST、分区父/叶关系、vacuum/analyze 滞后与死元组比例、无效索引和零扫描（保护 PK/UNIQUE 并提示统计重置/备库影响）、HOT 更新比例、顺序扫描和 freeze/xmin 视界。它们是线索，不是确定根因；不会建议自动 DROP INDEX。

---

## 4. 输出怎么看与双版本验证矩阵

先用摘要缩小 schema 和对象范围。分区父表自身不含叶子存储；叶子大小要单独查看，避免重复加总。索引 `idx_scan=0` 可能因统计重置、观察窗口或备库本地统计造成，PK/UNIQUE 还承担约束职责。HOT 比例仅在发生更新时有定义。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; 实机 `obj`、table 列表、`obj table sys_hm.check_param`、`obj table --schema=test`、`obj index`、`obj seq` 和 schema 过滤 smoke test 通过（exit 0）；`--exact`、分区、无效/未使用索引及其他排序场景仍为 `L1/L2_only`。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 实机 `obj`、table 列表、`obj table sys_hm.check_param`、`obj table --schema=test`、`obj index`、`obj seq` 和 schema 过滤 smoke test 通过（exit 0）；`--exact`、分区、无效/未使用索引及其他排序场景仍为 `L1/L2_only`。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; 实机 `obj`、table 列表、`obj table sys_hm.check_param`、`obj table --schema=test`、`obj index`、`obj seq` 和 schema 过滤 smoke test 通过（exit 0）；`--exact`、分区、无效/未使用索引及其他排序场景仍为 `L1/L2_only`。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 实机 `obj`、table 列表、`obj table sys_hm.check_param`、`obj table --schema=test`、`obj index`、`obj seq` 和 schema 过滤 smoke test 通过（exit 0）；`--exact`、分区、无效/未使用索引及其他排序场景仍为 `L1/L2_only`。 |

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 表尺寸或分区分布异常 | `obj table <name>`，分别核对父表和叶子 |
| dead tuple 多或维护滞后 | 在主库核实统计、autovacuum 设置及维护窗口 |
| 索引无效/零扫描 | 核实约束用途、统计 reset 和主备角色；不要仅凭零扫描删除 |
| HOT 低或顺序扫描高 | 对照更新列、fillfactor、选择性和真实工作负载 |
| freeze age/xmin 可疑 | `kbdiag maint freeze` 与 `kbdiag txn`，追查旧事务/槽 |
