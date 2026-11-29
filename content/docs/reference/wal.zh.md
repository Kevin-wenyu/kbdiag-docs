---
title: "wal：WAL、归档与 checkpoint"
description: "排查 WAL 规模与保留、归档积压和 checkpoint/bgwriter 写入平衡。"
weight: 205
---

> **实测基线（2026-11-29）**：V8/V9 已完成 S1–S6、S8、S9 真实注入与受控压力；S7 权限/兼容矩阵见同日独立只读验证。第 4 节按节点标明范围，主库注入不算作备库注入。摘录保留真实 PID/计数，敏感值已脱敏；时间点数据不是固定阈值。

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

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S5：实采 WAL 位置、目录与 inactive slot 保留信息，WAL 为 OK/0；S9 负载中采集完成；未强制造归档失败或 WAL 耗尽。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 保留此前 WAL/archive/checkpoint smoke；未在备库注入 WAL 耗尽或归档失败。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S5：实采 WAL 位置、目录与 inactive slot 保留信息，WAL 为 OK/0；S9 负载中采集完成；未强制造归档失败或 WAL 耗尽。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 保留此前 WAL/archive/checkpoint smoke；未在备库注入 WAL 耗尽或归档失败。 |
| standby checkpoint | `passed` | 命令已运行；输出展示 restartpoint attempts，不套用主库比例。 |


### 4.1 真实输出示例与证据范围

来源为本机 `/tmp/kbdiag-live-examples/v8/` 与 `v9/` 的干净捕获；已核对 text/JSON/退出码。代码合并基线为 `ca116f2`（包含 `a5ecce8` 与 `8ffcefb`）。片段只截取相关段落；未重新编造数值，也未将未注入的分支改成通过。

**V8 实采摘录** — `v8/s5-wal.txt`，代码 `a5ecce8`。

```text
[OVERVIEW]
  OK | wal
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:34:40Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[POSITION]
  lsn   0/9943728
  file  000000010000000000000009
[SYS_WAL]
  6 files, 80 MB
[WHAT KEEPS WAL HERE]
  max_wal_size         1024 MB
  wal_keep_segments    0 bytes  (0 x 16 MB)
  slot kbdiag_w2_slot  -  (inactive: kbdiag slots)
  slot repmgr_slot_2   0 bytes  (active)
  archiving            0 .ready files waiting
```

**V9 实采摘录** — `v9/s5-wal.txt`，代码 `8ffcefb`。

```text
[OVERVIEW]
  OK | wal
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:32:24Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[POSITION]
  lsn   10/3B463F20
  file  00000001000000100000003B
[SYS_WAL]
  63 files, 992 MB
[WHAT KEEPS WAL HERE]
  max_wal_size         1024 MB
  wal_keep_segments    0 bytes  (0 x 16 MB)
  slot kbdiag_w2_slot  -  (inactive: kbdiag slots)
  slot repmgr_slot_2   0 bytes  (active)
  archiving            0 .ready files waiting
```

实验室为 2c4g VM，压力为 4 个限速客户端、28 秒；未写满磁盘、耗尽连接、制造大规模锁风暴、长时 soak、真实回卷或授权过期。这些分支仍为 not_run 或 L1/L2_only；system 账号注入不能替代独立的 S7 权限矩阵。

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| WAL 超出预期或持续增长 | `kbdiag ha slots`、`kbdiag wal archive` 对照保留者与归档进度 |
| archiver 失败或 `.ready` 堆积 | 检查 archive_command、目标目录/容量及数据库日志 |
| checkpoint/bgwriter 写入分布异常 | 对照统计 reset、写入量与参数；不要仅凭累计次数改参数 |
