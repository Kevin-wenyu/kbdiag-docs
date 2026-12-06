---
title: "wal：WAL 体量、保留与归档状态"
linkTitle: "wal"
description: "检查 WAL 位点、sys_wal 目录大小、阻止回收的因素（复制槽/保留段）及归档进程健康度。"
weight: 120
aliases: ["/docs/reference/archive/"]
---

读取 WAL/回放位点、`sys_wal` 占用、保留原因（复制槽、`wal_keep_segments`、`.ready` 待归档队列）及归档状态（`kbdiag wal archive`）；只读检查，绝不切换、删除或触发 checkpoint。

## 用法

```bash
kbdiag wal
kbdiag wal archive
kbdiag wal --json
kbdiag wal archive --json
```

## 子命令与参数

| 命令 / 参数 | 说明 |
|---|---|
| `kbdiag wal` | 展示 LSN、WAL 文件、`sys_wal` 体积、`max_wal_size`、`wal_keep_segments`、复制槽与 `.ready` 数量 |
| `kbdiag wal archive` | 展示 `archive_mode`、`archive_command`、成功/失败计数与 `.ready`/`.done` 队列 |
| `--json` | 输出结构化 JSON（`wal.position`、`space.wal`、`slot.list`、`archive.ready`、`archive.status`） |

## 判定与输出解读

- **`wal`**：
  - **`OK`（`exit=0`）**：探针全部成功；若存在失效复制槽或待归档 `.ready` 文件，会在 `NEXT` 提示 `kbdiag slots` 或 `kbdiag wal archive`。
  - **`UNKNOWN`（`exit=3`）**：非监控账号（如 `kbdiag_ro`）跳过 `sys_ls_waldir()` / `sys_ls_archive_statusdir()`。
- **`wal archive`**：
  - **`WARN`（`exit=1`）**：归档已启用（主库非 `off`，或备库为 `always`）且有 `archive_command`，但最近一次失败晚于最近成功（或从未成功），告警 `archive.failing`。
  - **`OK`（`exit=0`）**：归档正常或未启用（`off` 或备库 `on`）。
  - **`UNKNOWN`（`exit=3`）**：`archive.status` 或 `archive.ready` 采集失败或权限跳过。

## 实测示例（KES V9 主库，80 列）

```text
wal  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    2026-12-06T15:17:59Z)

POSITION
--------
  lsn  : 10/53013B68
  file : 000000010000001000000053

SYS_WAL
-------
  usage : 39 files, 608 MB

WHAT KEEPS WAL HERE
-------------------
  max_wal_size      : 1024 MB
  wal_keep_segments : 0 bytes  (0 x 16 MB)
  archiving         : 0 .ready files waiting
  slots (1):
    repmgr_slot_2: 5678 kB (inactive)

NEXT
----
  kbdiag -h '/tmp' -p 54321 -U 'system' -d 'test' slots
    # inspect inactive replication slot retaining WAL
```

```text
wal archive  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    2026-12-06T15:17:59Z)

SETTINGS
--------
  archive_mode    : always
  archive_command : exit 0
  archive_timeout : 0 (off)

ARCHIVER  (COUNTING SINCE 2026-12-05T14:35:42Z)
-----------------------------------------------
  status    count  last_wal                      age
  --------  -----  ------------------------  -------
  archived     19  000000010000001000000052  50s ago
  failed        0  -                               -

WAITING
-------
  files : 0 .ready, 2 .done
```

## 关联命令

- [`kbdiag slots`]({{< relref "/docs/reference/slots" >}}) — 排查非活跃复制槽拉住 WAL 与 `xmin`
- [`kbdiag checkpoint`]({{< relref "/docs/reference/checkpoint" >}}) — 检查点触发比例与 bgwriter / backend 刷盘
- [`kbdiag space`]({{< relref "/docs/reference/space" >}}) — 排查 `data_directory`、`sys_wal` 与表空间磁盘余量
