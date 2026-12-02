---
title: "status：实例第一眼总览"
description: "快速查看角色、模式、复制延迟、会话活跃度、授权、连接水位、库摘要与本机磁盘。"
weight: 10
---

> 历史证据保留原始命令名、operation ID、PID 和计数；其中旧入口不是当前推荐用法。当前规范用法见第 2 节；JSON operation ID 保持兼容。没有重跑的分支不会因页面改名升级为通过。

## 1. 什么时候敲它（场景与边界）

登机或刚接入实例时运行 `kbdiag status`，一屏掌握实例生死概况：完整版本、`database_mode`、主备角色、运行时间、普通用户连接余量、会话活跃/等待/长事务概览（已排除后台 `Activity` 主循环）、授权剩余天数、流复制与回放延迟、数据库总大小及本机数据目录磁盘。它是第一眼分诊入口，不展开锁树、事务明细或逐库空间清单。

判定覆盖以下生死条件：
- **连接耗尽（`inst.connections`）**：普通用户已无法建连 → `FAIL`
- **流复制异常（`inst.upstream`、`repl.replay`）**：备库无 WAL receiver、非 streaming、最后消息超过 `wal_receiver_timeout` 或回放暂停 → `WARN`（主库上 `inst.upstream` 与 `repl.replay` 为 `not_applicable`）
- **本机磁盘（`inst.disk`）**：数据目录所在文件系统使用率 `>= 90%` → `WARN`，`>= 95%` → `FAIL`；远程连接读不到本机磁盘，标为 `not_applicable` 并在 `[COVERAGE]` 明确提示本机磁盘未检查
- **授权期限（`license.info`）**：剩余 `<= 30` 天 → `WARN`（`license.expiring`），已过期 → `FAIL`（`license.expired`）
- **会话权限遮蔽（`wait.summary`）**：非监控账号看不到他人会话时输出 `[REDACTED]` 并标 `UNKNOWN`（绝不假绿 `OK`）

## 2. 高频用法（直接复制）

```bash
kbdiag status
kbdiag status --json
kbdiag -h 10.10.10.22 -p 54321 -U system status
kbdiag status --help
```

`-h` 已让给 `--host`（对齐 `ksql`/`psql` 习惯），查看帮助请用 `--help`。只有本机 Unix socket 连接才能读取本机磁盘；经 TCP 或端口转发连接时，输出会在 `[COVERAGE]` 明确标明 `inst.disk: not_applicable (...; local disk was not inspected)`，防止把“未检查”误判为磁盘健康。

## 3. 背后执行的 SQL 与生产影响

采集实例基本信息（`inst.info`）、库总大小与最大库（`inst.databases`）、流复制及延迟（`repl.downstreams` / `inst.upstream` / `repl.replay`）、授权天数（`license.info`）、会话等待分组汇总（`wait.summary`）以及本机 socket 下的 `statfs`。全程单连接、只读事务、带 `lock_timeout`，不扫描业务表、不自动执行 `EXPLAIN`、不修改集群状态。

## 4. 输出怎么看与双版本验证矩阵

先核对首行（版本、角色、`database_mode`、`user@location`、`endpoint`）及顶部的 `[COVERAGE]`、`[REDACTED]`、`[FINDINGS]`，再扫 `[INSTANCE]`、`[REPLICATION]` 与 `[STORAGE]`。完整逐库大小清单请用 `kbdiag space` 查看。

| 节点 / 场景 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`（`a73abfd`）：80 列 `[INSTANCE]` / `[REPLICATION]` / `[STORAGE]`、`oracle` 模式、`82d remaining`、`replay_lag`、空闲 `0 active` |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`（`a73abfd`）：本机 `OK/0` 展示 `upstream`/`replay`，空闲 `0 active` |
| KES V9 primary（`system` 与 `kbdiag_ro`） | `passed` | `KingbaseES V009R002C016`（`a73abfd`）：`system` `OK/0`（已排除 `WalSenderMain` 误计）；`kbdiag_ro` 退出 `3`（`UNKNOWN`）并在 `[REDACTED]` 提示 `wait.summary.*` 权限遮蔽 |
| KES V9 standby（本机及 `-h` 远程） | `passed` | `KingbaseES V009R002C016`（`a73abfd`）：本机 `OK/0` 展示 `upstream`/`replay`；`-h 10.10.10.22 -p 54321` 远程在 `[COVERAGE]` 提示未检查本机磁盘 |
| 磁盘 `>=90%/95%`、授权临期/过期、回放暂停、连接耗尽 | `L1/L2_only` | 由单元与场景测试覆盖（`TestStatusDiskThresholds`、`TestStatusVitalSignals`）；未在 2c4g 虚拟机做写满磁盘/断联故障注入 |

### 4.1 真实输出示例与证据范围

以下均为代码 `a73abfd`（`go vet ./... && go test ./...` 8 个包 1021 项全通过）在 80 列终端下的实机原始输出。

**V8 主库（本机 Unix socket）** — `kes8-node1`，`system`：

```text
status  OK  (KingbaseES V008R006C009B0014, primary, oracle, system@local,
    endpoint=/tmp/.s.KINGBASE.54321, 2026-12-02T08:46:49Z)
[INSTANCE]
  uptime       2d 23h  (since 2026-11-29 09:11:14)
  data_dir     /data/kingbase/data  (port 54321)
  connections  1 / 97  (max 100, reserved 3)
  activity     0 active, 0 waiting, 0 idle-in-txn
  license      82d remaining
[REPLICATION]
  downstreams  1
  name   address      state      sync   replay_lag
  node2  10.10.10.12  streaming  async  0 bytes
[STORAGE]
  databases    4, total 60 MB  (largest: test 16 MB)
  data_disk    7744 MB / 128 GB used (6%), 120 GB free
```

**V9 备库（通过 `-h` 远程连接）** — `kes9-node1` -> `10.10.10.22:54321`，`system`：

```text
status  OK  (KingbaseES V009R002C016, standby, oracle, system@remote,
    endpoint=10.10.10.22:54321, 2026-12-02T08:46:49Z)
[COVERAGE]
  inst.disk: not_applicable (remote connection; local disk was not inspected)
[INSTANCE]
  uptime       2d 23h  (since 2026-11-29 09:11:24)
  data_dir     /data/kingbase/data  (port 54321)
  connections  1 / 97  (max 100, reserved 3)
  activity     0 active, 0 waiting, 0 idle-in-txn
  license      172d remaining
[REPLICATION]
  upstream     streaming from 10.10.10.21:54321 (slot repmgr_slot_2, msg 22s
    ago)
  replay       active, lag 0 bytes
  downstreams  0
[STORAGE]
  databases    5, total 26 GB  (largest: oneta_demo 26 GB)
  data_disk    unavailable (remote connection)
```

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 连接打满或 `activity` 异常偏高 | 用 `kbdiag session` 查看连接来源、阻塞与等待分布 |
| 备库无 receiver、断开或回放暂停 | 在备库跑 `kbdiag repl`，并在主库跑 `kbdiag slots` |
| 磁盘空间告警（`>= 90%`） | 用 `kbdiag space` 与 `kbdiag wal` 排查表空间与 WAL 积压 |
| 授权临期（`<= 30d`）或已过期 | 用 `kbdiag server license` 查看完整授权详情 |
