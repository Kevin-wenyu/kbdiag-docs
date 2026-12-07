---
title: "slots：复制槽与 WAL / xmin 保留"
linkTitle: "slots"
description: "列出复制槽、消费进程 PID、保留 WAL 字节数及拉住 xmin/catalog_xmin 视界的不活跃槽。"
weight: 150
---

读取 `sys_replication_slots` 并对比主库当前 LSN（或备库回放 LSN）计算保留 WAL 字节，或通过 `kbdiag slots <name>` 钻取单个复制槽画像；只读检查，绝不删除或修改复制槽。

## 用法

```bash
kbdiag slots
kbdiag slots repmgr_slot_2          # 单复制槽 L2 明细画像（plugin、xmin、wal_status）
kbdiag slots repmgr_slot_2 --json
```

## 常用参数

| 参数 | 说明 |
|---|---|
| `[name]` | 按精确槽名查看单槽明细（`slot.detail`，含 `plugin`、`database`、`temporary`、`confirmed_flush_lsn` 及服务端支持时的 `wal_status`） |
| `--json` | 输出结构化 JSON（`slot.list` 与 `slot.detail`） |

## 判定与输出解读

- **`WARN`（`exit=1`）**：存在 `active = false` 的复制槽（`slot.inactive`）或 `wal_status = unreserved`（`slot.wal_lost`）；输出并给出对应的 `kbdiag txn --xid <id>` 跳转建议。
- **`FAIL`（`exit=2`）**：`slot.wal_lost`，`wal_status = lost`（所需 WAL 段已被回收丢失）。
- **`OK`（`exit=0`）**：活跃且健康的复制槽（全量列表下无复制槽也为 `OK`）。在缺少 `wal_status` 列的 KES 版本（如 V8R6）中按版本能力说明处理，不误报 `UNKNOWN` 或 `Redacted`。
- **`UNKNOWN`（`exit=3`）**：探针失败、超时，或指定槽名不存在（`slot.not_found`，保留 `slot.detail.status="ok"` 与 `rows=[]`）。

## 实测示例（KES V9 主库，80 列）

```text
slots  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    2026-12-06T15:19:32Z)

SLOTS
-----
  count : 1
  row 1
    name        : repmgr_slot_2
    type        : physical
    active      : yes (pid 3977)
    retained    : 0 bytes
    xmin        : 146276
    xmin age    : 0
    restart_lsn : 10/53018B10
```

## 关联命令

- [`kbdiag wal`]({{< relref "/docs/reference/wal" >}}) — 结合 `sys_wal` 体量查看复制槽与归档保留
- [`kbdiag repl`]({{< relref "/docs/reference/repl" >}}) — 检查下游流复制状态与备库接收回放情况
- [`kbdiag vacuum`]({{< relref "/docs/reference/vacuum" >}}) / [`kbdiag txn`]({{< relref "/docs/reference/txn" >}}) — 排查死元组堆积与阻塞 `xmin` 推进的长事务
