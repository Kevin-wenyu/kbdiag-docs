---
title: "object：对象盘点、表、索引与序列检查"
linkTitle: "object"
description: "按 schema 盘点当前库对象，并钻取表、索引与序列。"
weight: 90
aliases: ["/docs/reference/obj/", "/docs/reference/table/", "/docs/reference/top-objects/", "/docs/reference/seq/"]
---

先用 `object` / `object summary` 盘点当前库对象分布，再通过 `object table [name]`、`object index [name]`、`object seq [name]` 深入检查。可重复指定 `--schema`，或用 `--all-schemas` 包含系统 schema。只读安全：绝不执行 `VACUUM` 或 `DROP INDEX`。

## 用法

```bash
kbdiag object                                     # 按 schema/类型汇总（无锁估算）
kbdiag object summary --schema app --exact        # 有限预算内开启精确测量
kbdiag object table --schema app --by=dead        # size | rows | dead | seq_scan
kbdiag object table app.orders                    # 单表 6 维线索与索引明细
kbdiag object index --schema app --unused         # 零扫描索引列表（仅供排查参考）
kbdiag object seq --schema app                    # 按剩余容量风险排序序列
```

## 子命令与参数

| 命令 / 参数 | 说明 |
|---|---|
| `object` / `object summary` | 按 schema 与对象类型统计数量和估算体积 |
| `object table [name]` | 按维度排序表（`--by=size\|rows\|dead\|seq_scan`、`--partitioned`）或 6 维钻取单表 |
| `object index [name]` | 排序索引（`--by=size\|scans`、`--unused`、`--invalid`）或检查单索引状态 |
| `object seq [name]` | 检查序列数据类型上限与剩余可分配容量 |
| `--schema`、`--all-schemas`、`--exact` | 限定 schema 范围；主动启用精确体积探测（默认预算 `--exact-budget 20`） |

## 判定与输出解读

- **`FAIL`（`exit=2`）**：非循环序列耗尽（`seq.exhausted`，剩余 `0`）；若开启了序列缓存（`cache_size > 1`），报告会注明既有会话缓存用完前仍可能短暂插入成功，而新分配已立即失败。
- **`WARN`（`exit=1`）**：存在失效/未就绪索引，或表级禁用 autovacuum 且死元组超线（仍有剩余容量的序列只作展示排序，待耗尽才触发 `FAIL`）。
- **`UNKNOWN`（`exit=3`）**：`--exact` 超出 `--exact-budget` 预算（明确标在 `[COVERAGE]`，不静默漏测）、备库查 `--unused`（扫描计数仅限本机）、受限序列无权读取，或单表 `size`/`indexes` 探针采集失败。

## 实测示例（KES V9 主库节选，80 列）

```text
obj.tables  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    db=test, 2026-12-02T15:34:53Z)

[SCOPE]
  scope=current database, schemas=kb_obj_day3

[TABLES]  4 rows  by=dead
  +- kb_obj_day3.orders [none]
     > size: self=64 kB subtree=64 kB exact=-
     > tuples: est=500 live=500 dead=250 seq_scans=3
  +- kb_obj_day3.events [parent]
     > size: self=0 bytes subtree=16 kB exact=-
     > tuples: est=150 live=0 dead=0 seq_scans=0
  +- kb_obj_day3.events_p1 [leaf]
     > size: self=8192 bytes subtree=8192 bytes exact=-
     > tuples: est=99 live=99 dead=0 seq_scans=0

[NEXT]
  kbdiag object table '"kb_obj_day3"."orders"' # drill one table
  kbdiag object index --schema 'kb_obj_day3' # inspect indexes
```

## 关联命令

- [`kbdiag vacuum`]({{< relref "/docs/reference/vacuum" >}}) — 排查当前库死元组与 autovacuum 禁用情况
- [`kbdiag freeze`]({{< relref "/docs/reference/freeze" >}}) — 检查当前库表与全实例库龄冻结余量
- [`kbdiag space`]({{< relref "/docs/reference/space" >}}) — 查看数据库总体占盘、WAL 与文件系统余量
