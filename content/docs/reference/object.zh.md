---
title: "object"
description: "按 schema 盘点当前库对象，并钻取表、索引与序列。"
weight: 90
aliases: ["/docs/reference/obj/", "/docs/reference/table/", "/docs/reference/top-objects/", "/docs/reference/seq/"]
---

先用 `object` / `object summary` 盘点当前库对象分布，再通过 `object table [表名]`、`object index [索引名]`、`object seq [序列名]` 深入检查。可重复指定 `--schema`，或用 `--all-schemas` 包含系统 schema。

## 常用命令

```bash
kbdiag object                                     # 按 schema/类型汇总（默认估算）
kbdiag object summary --schema app --exact --exact-budget 20
kbdiag object table --schema app --by=dead        # 表排序（size|rows|dead|seq_scan）
kbdiag object table app.orders                    # 单表 6 维线索与索引详情
kbdiag object index --schema app --unused         # 零扫描索引列表（仅供排查参考）
kbdiag object seq --schema app                    # 按剩余容量风险排序序列
```

- 默认基于 `relpages` 估算大小，不加对象锁；`--exact` 仅在 `--exact-budget` 预算内取精确大小，超预算会标 `UNKNOWN`（退出码 `3`），不隐藏跳过对象。
- 目标查找遵循 SQL 标识符引号规则并与 `--schema` 一致；全程只读，绝不自动 `DROP INDEX` 或执行维护操作。

## 输出示例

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

- **单表 6 维排查**：`object table <name>` 展示存储、死元组与清理时间、索引健康度、HOT 更新率、顺序扫描及冻结 age，并标明表持久化属性（`permanent` / `unlogged` / `temporary`）。
- **备库与权限口径**：表与索引扫描计数仅反映当前节点；备库跑 `object index --unused` 或非监控账号无法读取受限序列值时均诚实返回 `UNKNOWN`（退出码 `3`）。

## 告警规则与下一步

| 现象 / 触发条件 | 级别 | 下一步 |
|---|---|---|
| 表关闭 autovacuum 且死元组超阈值 | `WARN` | `kbdiag vacuum`、`kbdiag lock` |
| 存在失效索引（`invalid` / `not ready`） | `WARN` | `kbdiag object table <表名>` |
| 非循环序列耗尽（`left = 0`） | `FAIL` | 按建议核对并扩容序列（`ALTER SEQUENCE` / 升 `bigint`） |
