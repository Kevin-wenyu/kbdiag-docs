---
title: "wal：WAL、归档与 checkpoint"
description: "排查 WAL 规模与保留、归档积压和 checkpoint/bgwriter 写入平衡。"
weight: 205
---

> **证据基线**：2.0 代码与 L1/L2 测试；KES V8/V9 barn 实机验收待完成，均为 **L1/L2_only**。

---

## 1. 什么时候敲它（场景与边界）

`kbdiag wal` 查看 WAL 目录体量、配置和复用/保留线索；`wal archive` 检查 archiver 最近成功/失败与 `.ready` backlog；`wal checkpoint` 查看最近 checkpoint、累计 checkpoint/bgwriter 写入和相关设置。

WAL 量大可能与写入量、checkpoint 回收、复制槽或归档滞后有关，单个指标不能定根因。checkpoint 计数是累计值，不能仅凭数量断定 checkpoint 过频。

---

## 2. 高频用法（直接复制）

```bash
kbdiag wal
kbdiag wal archive
kbdiag wal checkpoint
kbdiag wal --json
```

`archive` 关注归档状态和 `.ready` 最老等待；`checkpoint` 同时对照 checkpoint、bgwriter 与 backend 指标。

---

## 3. 背后执行的 SQL 与生产影响

读取服务器 WAL、归档状态、checkpoint/bgwriter 统计及配置视图，不触碰 WAL 文件、不执行 checkpoint，也不清理归档队列。计数是从 stats reset 累计；reset 时间需结合输出核对。

备库上的 checkpoint 计数代表 restartpoint 尝试；不能把它与主库 checkpoint 次数直接比较或套用比例。归档 `.ready` backlog 是文件状态证据，不应手工删除来“清空告警”。

---

## 4. 输出怎么看与双版本验证矩阵

WAL 大小与 `max_wal_size`、`wal_keep_segments`、归档状态和 slot 保留一起看。`.ready` 持续积压且最后失败晚于成功（或从未成功）时，检查 archive command 和服务器日志。checkpoint/bgwriter 对照 `buffers_checkpoint`、`buffers_clean`、`buffers_backend`、`maxwritten_clean`，并考虑运行时长与 reset 窗口。

| 环境 | 验证状态 | 说明 |
|---|---|---|
| KES V8 | `L1/L2_only` | barn 实机验收待完成 |
| KES V9 | `L1/L2_only` | barn 实机验收待完成 |
| standby checkpoint | `not_applicable` 差异说明 | 展示 restartpoint attempts，不套主库比例 |

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| WAL 超出预期或持续增长 | `kbdiag ha slots`、`kbdiag wal archive` 对照保留者与归档进度 |
| archiver 失败或 `.ready` 堆积 | 检查 archive_command、目标目录/容量及数据库日志 |
| checkpoint/bgwriter 写入分布异常 | 对照统计 reset、写入量与参数；不要仅凭累计次数改参数 |
