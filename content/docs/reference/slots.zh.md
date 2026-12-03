---
title: "slots：复制槽与 WAL / xmin 保留"
linkTitle: "slots"
description: "列出复制槽、消费进程 PID、保留 WAL 字节数及拉住 xmin/catalog_xmin 视界的不活跃槽。"
weight: 150
---

读取 `sys_replication_slots` 并对比主库当前 LSN（或备库回放 LSN）计算保留 WAL 字节；只读检查，绝不删除或修改复制槽。

## 用法

```bash
kbdiag slots
kbdiag slots --json
```

## 常用参数

| 参数 | 说明 |
|---|---|
| `--json` | 输出结构化 JSON（`slot.list`，含 `xmin`、`catalog_xmin`、`restart_lsn`、`retained_wal_bytes`） |

## 判定与输出解读

- **`WARN`（`exit=1`）**：`slot.inactive`，存在 `active = false` 的复制槽；输出标出保留 WAL 以及卡住 vacuum 视界的 `xmin` / 逻辑槽 `catalog_xmin`，默认将阻塞视界的失效槽优先排在最前。
- **`OK`（`exit=0`）**：无失效复制槽或当前实例未配置复制槽。
- **`UNKNOWN`（`exit=3`）**：探针失败或超时；探针成功时若 `restart_lsn` 非空但差值为空，输出中会提示保留量未知（此时失活槽仍判 `WARN`，活跃槽仍判 `OK`）。

## 实测示例（KES V9 主库，80 列）

```text
slots  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    2026-12-03T03:37:18Z)
[SLOTS]
  1
  repmgr_slot_2  physical  active=yes (pid 97839)  retained=0 bytes
    xmin=6718  xmin_age=0  restart_lsn=10/40110000
```

## 关联命令

- [`kbdiag wal`]({{< relref "/docs/reference/wal" >}}) — 结合 `sys_wal` 体量查看复制槽与归档保留
- [`kbdiag repl`]({{< relref "/docs/reference/repl" >}}) — 检查下游流复制状态与备库接收回放情况
- [`kbdiag vacuum`]({{< relref "/docs/reference/vacuum" >}}) / [`kbdiag txn`]({{< relref "/docs/reference/txn" >}}) — 排查死元组堆积与阻塞 `xmin` 推进的长事务
