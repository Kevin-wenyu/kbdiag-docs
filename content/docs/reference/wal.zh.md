---
title: "wal：位置、体量与归档"
description: "排查 WAL 位置、体量、保留原因与归档积压。"
weight: 120
aliases: ["/docs/reference/archive/"]
---

> 历史证据保留原始命令名、operation ID、PID 和计数；其中旧入口不是当前推荐用法。当前规范用法见第 2 节；JSON operation ID 保持兼容。没有重跑的分支不会因页面改名升级为通过。

## 1. 什么时候敲它（场景与边界）

`kbdiag wal` 查看 WAL 目录体量、配置和复用/保留线索；`wal archive` 检查 archiver 最近成功/失败与 `.ready` backlog；`checkpoint` 查看最近 checkpoint、累计 checkpoint/bgwriter 写入和相关设置。

WAL 量大可能与写入量、checkpoint 回收、复制槽或归档滞后有关，单个指标不能定根因。checkpoint 计数是累计值，不能仅凭数量断定 checkpoint 过频。

## 2. 高频用法（直接复制）

```bash
kbdiag wal
kbdiag wal archive
kbdiag checkpoint
kbdiag wal --json
```

`archive` 关注归档状态和 `.ready` 最老等待；`checkpoint` 同时对照 checkpoint、bgwriter 与 backend 指标。

## 3. 背后执行的 SQL 与生产影响

读取服务器 WAL、归档状态、checkpoint/bgwriter 统计及配置视图，不触碰 WAL 文件、不执行 checkpoint，也不清理归档队列。计数是从 stats reset 累计；reset 时间需结合输出核对。

备库上的 checkpoint 计数代表 restartpoint 尝试；不能把它与主库 checkpoint 次数直接比较或套用比例。归档 `.ready` backlog 是文件状态证据，不应手工删除来“清空告警”。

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

### 历史补充：archive

采集于 2026-10-07（UTC+08），本地 KingbaseES V008R006C009B0014 主节点和备节点，数据库 `test`。工具是 Go 版源码提交 `96c874f` 编译的 `~/kbdiag`（linux/amd64 静态二进制）。这是测试环境实测，不代表生产环境验收。没有注入故障。主库的 WAL 归档在实验环境里本来就在失败（`archive_command` 调 `sys_rman archive-push`，最后一次成功在 21 天前），所以下面的 WARN 就是实验环境的真实状态；失败原因这一页没有去查，因为 kbdiag 不读服务器日志。数值只属于本次采样。

### 用法

```text
kbdiag archive [--json]
```

没有自己的参数。连接参数和 [`session`]({{< relref "/docs/reference/session" >}}) 相同。

### 主库：归档在失败

```bash
~/kbdiag wal archive
echo EXIT_CODE=$?
```

```text
archive  WARN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:20:55+08:00)

[WARN] archive.failing  archiving is failing: the last attempt failed (0000000300000000000000A3, 6s ago) and the last success was 21d 3h ago (0000000300000000000000A2); 22590 failures since the statistics reset. WAL that is not archived stays in sys_wal and is missing from the backups
  verify: kbdiag space  # how big sys_wal has grown; why archive_command fails is in the server log (log_directory)

settings
  archive_mode     always
  archive_command  export TZ=Asia/Shanghai;/home/kingbase/cluster/install/kingbase/bin/sys_rman --config /rman/kbbr_repo/sys_rman.conf --stanza=kingbase archive-push %p
  archive_timeout  0 (off)

archiver  (counting since 2026-09-15 23:12:34)
  archived  35     last 0000000300000000000000A2  21d 3h ago
  failed    22590  last 0000000300000000000000A3  6s ago

waiting: 38 .ready, 174 .done  (oldest .ready 21d 3h)
EXIT_CODE=1
```

- `archive.failing`（WARN）的线是“最后一次尝试失败了”：最后一次失败晚于最后一次成功，或者从没成功过。没归档的 WAL 会留在 `sys_wal`，备份里缺这几段，但业务照常，所以是 WARN。
- `settings` 显示 `archive_mode`、`archive_command` 和 `archive_timeout`。kbdiag 先排除主动配置的情况：`archive_mode=off` 不判；备库上 `archive_mode=on` 也不判，因为备库只有 `always` 才归档。
- `archiver` 是服务器的归档统计，从统计重置时间开始算：成功和失败各多少次，各自最后一个 WAL 文件和多久前。
- `waiting` 数 `.ready`（等着归档的 WAL）和 `.done` 文件，以及最老的 `.ready` 等了多久。它只展示，不能影响结论。
- `verify` 指向 `kbdiag space`（看 `sys_wal` 撑到多大）。命令为什么失败，只在服务器日志（`log_directory`）里有。
- `archive_command` 为空不判：PostgreSQL 文档说这时 WAL 会一直留着，但 KingbaseES 上没核实，文本只写 `(empty)`。

### 备库

```bash
~/kbdiag wal archive
echo EXIT_CODE=$?
```

```text
archive  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-10-07T17:21:02+08:00)

settings
  archive_mode     always
  archive_command  export TZ=Asia/Shanghai;/home/kingbase/cluster/install/kingbase/bin/sys_rman --config /rman/kbbr_repo/sys_rman.conf --stanza=kingbase archive-push %p
  archive_timeout  0 (off)

archiver  (counting since 2026-10-07 16:49:26)
  archived  38  last 0000000300000000000000C8  2m 17s ago
  failed    0

waiting: 0 .ready, 212 .done
EXIT_CODE=0
```

备库是 `archive_mode=always`，所以它也归档。它从自己启动时开始计数，这里成功、没有积压，所以是 OK。

### 没有权限时

```bash
PGPASSWORD=... ~/kbdiag --host 127.0.0.1 -U kbdiag_ro archive
echo EXIT_CODE=$?
```

```text
archive  WARN  (KingbaseES V008R006C009B0014, primary, kbdiag_ro@remote, 2026-10-07T17:21:09+08:00)

[WARN] archive.failing  archiving is failing: the last attempt failed (0000000300000000000000A3, 20s ago) and the last success was 21d 3h ago (0000000300000000000000A2); 22590 failures since the statistics reset. WAL that is not archived stays in sys_wal and is missing from the backups
  verify: kbdiag space  # how big sys_wal has grown; why archive_command fails is in the server log (log_directory)

settings
  archive_mode     always
  archive_command  export TZ=Asia/Shanghai;/home/kingbase/cluster/install/kingbase/bin/sys_rman --config /rman/kbbr_repo/sys_rman.conf --stanza=kingbase archive-push %p
  archive_timeout  0 (off)

archiver  (counting since 2026-09-15 23:12:34)
  archived  35     last 0000000300000000000000A2  21d 3h ago
  failed    22590  last 0000000300000000000000A3  20s ago

waiting: skipped  (insufficient_privilege 42501: permission denied for function sys_ls_archive_statusdir)
EXIT_CODE=1
```

`kbdiag_ro` 不能调 `sys_ls_archive_statusdir`，所以 `waiting` 是 `skipped`。这个 probe 只展示，不允许影响结论。finding 本身来自统计视图，这个账号读得到。

### 退出码

| 退出码 | 含义 |
|---|---|
| 0 | OK |
| 1 | WARN：最后一次归档失败 |
| 3 | UNKNOWN：有数据没采到或看不到 |
| 64 | 参数错误 |
| 69 | 连不上数据库 |

[返回使用手册]({{< relref "/docs/reference" >}})

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| WAL 超出预期或持续增长 | `kbdiag slots`、`kbdiag wal archive` 对照保留者与归档进度 |
| archiver 失败或 `.ready` 堆积 | 检查 archive_command、目标目录/容量及数据库日志 |
| checkpoint/bgwriter 写入分布异常 | 对照统计 reset、写入量与参数；不要仅凭累计次数改参数 |
