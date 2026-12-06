---
title: "vacuum：死元组与 autovacuum 诊断"
linkTitle: "vacuum"
description: "检查当前库死元组、autovacuum 触发阈值、正在运行的 vacuum 及全局开关。"
weight: 100
aliases: ["/docs/reference/maint/"]
---

读取当前库 `sys_stat_user_tables`、`pg_class.reloptions`、`sys_stat_progress_vacuum` 与 autovacuum 参数开关；只读检查，绝不执行 `VACUUM`。

## 用法

```bash
kbdiag vacuum
kbdiag vacuum --schema app --limit 20
kbdiag vacuum --all-schemas
kbdiag vacuum --json
```

## 常用参数

| 参数 | 说明 |
|---|---|
| `--schema name` | 按 schema 过滤表（可重复；与 `--all-schemas` 互斥） |
| `--all-schemas` | 纳入 `sysmac`、`sys_hm`、`kdb_schedule` 等系统 schema |
| `--limit N` | 最多展示 N 张表（默认 `20`，`0` 不限制；判定仍覆盖作用域全部表） |
| `--json` | 输出结构化 JSON（`vacuum.tables`、`vacuum.progress`、`vacuum.settings`） |

## 判定与输出解读

- **`WARN`（`exit=1`）**：全局开关关闭（`vacuum.disabled`），或表级关闭了 `autovacuum_enabled=off` 且死元组已超过 `threshold + scale_factor * reltuples`（`vacuum.table_disabled`）。
- **`UNKNOWN`（`exit=3`）**：`vacuum.settings` / `vacuum.progress` 采集失败或跳过（含备库参数失败），或因 `track_counts=off` 跳过表统计。
- **`OK`（`exit=0`）**：开关开启且无禁用表超线；表过线（`due=yes`）但 `autovacuum=on` 属正常排队队列，不报错。备库上表统计与清理进度均为 `not_applicable`。

## 实测示例（KES V9 主库，80 列）

```text
vacuum  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, db=test,
    2026-12-06T15:17:58Z)

SCOPE
-----
  schemas=non-system (current database; pass --schema or --all-schemas)

SETTINGS
--------
  autovacuum   : on  (3 workers, naptime 1m 0s)
  track_counts : on
  threshold    : 50 + 0.2 x reltuples
  No running vacuum operations observed

TABLES IN TEST
--------------
  1, most dead tuples first
  row 1
    table           : public.kbdiag_s1_lock_target
    dead            : 0
    live            : 0
    threshold       : 50
    due             : -
    autovacuum      : on
    last autovacuum : never
    last vacuum     : never
```

## 关联命令

- [`kbdiag freeze`]({{< relref "/docs/reference/freeze" >}}) — 事务号年龄与冻结余量排查
- [`kbdiag txn`]({{< relref "/docs/reference/txn" >}}) — 排查阻塞死元组回收的最老事务
- [`kbdiag slots`]({{< relref "/docs/reference/slots" >}}) — 排查拉住 `xmin` 视界的复制槽
