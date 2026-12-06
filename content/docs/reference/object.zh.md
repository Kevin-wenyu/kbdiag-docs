---
title: "object：对象盘点、表、索引与序列检查"
linkTitle: "object"
description: "按 schema 盘点当前库对象，并钻取表、索引与序列。"
weight: 90
aliases: ["/docs/reference/obj/", "/docs/reference/table/", "/docs/reference/top-objects/", "/docs/reference/seq/"]
---

先用 `object` / `object summary` 盘点当前库对象分布，再通过 `object table [name]`、`object index [name]`、`object seq [name]` 深入检查。默认排除系统内置 schema（含 `sys_hm` 与 `kdb_schedule`），同时在摘要中统计对象总数并列出空 schema；可重复指定 `--schema`，或用 `--all-schemas` 包含系统 schema。只读安全：绝不执行 `VACUUM` 或 `DROP INDEX`。

## 用法

```bash
kbdiag object                                     # 按 schema/类型汇总（无锁估算 + 总计）
kbdiag object summary --schema app --exact        # 有限预算内开启精确测量
kbdiag object table --schema app --by=dead        # size | rows | dead | seq_scan
kbdiag object table app.orders                    # 单表 6 维线索与索引明细
kbdiag object index app.idx_orders_created        # 单索引薄画像（扫描、定义、所属父表）
kbdiag object index --schema app --unused         # 零扫描索引列表（仅供排查参考）
kbdiag object seq --schema app                    # 按剩余容量风险排序序列
```

## 子命令与参数

| 命令 / 参数 | 说明 |
|---|---|
| `object` / `object summary` | 按 schema 与对象类型统计数量和估算体积，并汇总对象总数与空 schema |
| `object table [name]` | 按维度排序表（`--by=size\|rows\|dead\|seq_scan`、`--limit N` 默认 `20` / `0` 不限、`--partitioned`）或 6 维钻取单表（传 `[name]` 时传入列表专用参数返回退出码 `64`） |
| `object index [name]` | 排序索引（`--by=size\|scans`、`--limit N` 默认 `20` / `0` 不限、`--unused`、`--invalid`）或按作用域唯一解析单索引明细（`obj.index.detail`；传目标名时不可混用 `--unused`/`--invalid`，退出码 `64`） |
| `object seq [name]` | 检查序列数据类型上限与剩余可分配容量（`--limit N` 默认 `20` / `0` 不限） |
| `--schema`、`--all-schemas`、`--exact` | 限定 schema 范围；主动启用精确测量（`pg_relation_size`/`pg_table_size`，备库索引扫描列保留 `NULL`；`[NEXT]` 透传 `-d` 与连接上下文） |

## 判定与输出解读

- **`FAIL`（`exit=2`）**：非循环序列耗尽（`seq.exhausted`，剩余 `0`）；若开启了序列缓存（`cache_size > 1`），报告会注明既有会话缓存用完前仍可能短暂插入成功，而新分配已立即失败。
- **`WARN`（`exit=1`）**：索引失效或未就绪（`obj.index_invalid`），或表级禁用 autovacuum 且死元组超线（单索引画像仅呈现客观计数与定义，绝不虚构膨胀率或 `DROP INDEX` 建议）。
- **`UNKNOWN`（`exit=3`）**：`--exact` 超出预算或加锁超时、目标索引未找到或跨 schema 同名歧义（`obj.index_not_found` / `obj.index_ambiguous`，即使 `--all-schemas` 也不自动猜测）、备库查 `--unused`、受限序列无权读取或部分探针缺失。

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
