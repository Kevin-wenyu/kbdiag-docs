---
title: "status：实例第一眼总览"
description: "快速查看角色、复制、启动时间、连接、数据库大小与本机磁盘。"
weight: 5
---

> **实测基线（2026-11-29）**：V8/V9 已完成 S1–S6、S8、S9 真实注入与受控压力；S7 权限/兼容矩阵见同日独立只读验证。第 4 节按节点标明范围，主库注入不算作备库注入。摘录保留真实 PID/计数，敏感值已脱敏；时间点数据不是固定阈值。

---

## 1. 什么时候敲它（场景与边界）

刚接入实例时运行 `kbdiag status`，先确认完整版本/模式、主备角色、复制概况、运行时间、普通用户连接水位、各数据库大小和本机数据目录磁盘。它是第一眼概览，不展开锁树、事务或 WAL 归档细节。

判定只覆盖两条：普通用户已经无法连接报 `inst.connections` FAIL；备库未接收 WAL 报 `inst.upstream` WARN。主库上 upstream 为 `not_applicable`；远程连接读不到本机磁盘，disk 为 `not_applicable`，不应解读成磁盘健康。

---

## 2. 高频用法（直接复制）

```bash
kbdiag status
kbdiag status --json
kbdiag --host 127.0.0.1 -U monitor status
```

本机 Unix socket 或明确确认指向目标节点的连接方式可读取本机磁盘；经代理/端口转发时，即使 host 看起来像 localhost，也先核实实际目标。

---

## 3. 背后执行的 SQL 与生产影响

读取实例身份、下游/上游复制状态、数据库连接/大小和可用的本机磁盘信息。单连接、只读采集；不扫描业务表，不做切换或修复。远程连接不会用服务器路径假装本机 statfs 结果。

普通用户连接数已到上限会 FAIL；备库无 receiver、receiver 非 streaming 或最后消息超过 `wal_receiver_timeout` 会 WARN。其它未采到或被权限遮蔽的数据保留 UNKNOWN/缺失语义。

---

## 4. 输出怎么看与双版本验证矩阵

先核对版本、`database_mode`、角色和连接目标；然后看连接可用数、复制状态、uptime、数据库大小和磁盘剩余空间。`OK` 只代表上述两条没有触发，不代表锁、事务或归档均正常。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S9：4 个限速客户端持续 28 秒，负载中及清理后 status 均 OK/0；未注入连接耗尽或 receiver 丢失。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 最终干净状态 status/check 均 OK/0；保留此前 smoke 证据；未在备库注入过载或 receiver 丢失。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S9：4 个限速客户端持续 28 秒，负载中及清理后 status 均 OK/0；未注入连接耗尽或 receiver 丢失。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 最终干净状态 status/check 均 OK/0；保留此前 smoke 证据；未在备库注入过载或 receiver 丢失。 |
| 远程磁盘 probe | `not_applicable` | 无法读取目标主机本地 statfs。 |


### 4.1 真实输出示例与证据范围

来源为本机 `/tmp/kbdiag-live-examples/v8/` 与 `v9/` 的干净捕获；已核对 text/JSON/退出码。代码合并基线为 `ca116f2`（包含 `a5ecce8` 与 `8ffcefb`）。片段只截取相关段落；未重新编造数值，也未将未注入的分支改成通过。

**V8 实采摘录** — `v8/s9-status.txt`，代码 `a5ecce8`。

```text
[OVERVIEW]
  OK | status
  KingbaseES V008R006C009B0014 | primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:34:58Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[INST.INFO]
  version         V008R006C009B0014
  data_directory  /data/kingbase/data
  port            54321
  start_time      2026-11-29 09:11:14  (up 6h 23m)
  connections     5 / 97  (max_connections 100 - superuser_reserved 3)
[INST.DOWNSTREAMS]
  1
  name   address      state      sync
  node2  <lab-ip>  streaming  async
[INST.UPSTREAM]
  not_applicable  (primary)
[INST.DATABASES]
  4, total 59 MB
  test      15 MB
  esrep     15 MB
  kingbase  15 MB
  security  14 MB
[INST.DISK  (FILESYSTEM OF DATA_DIRECTORY)]
  used  7743 MB / 128 GB  (6%)
  free   120 GB
...
```

**V9 实采摘录** — `v9/s9-status.txt`，代码 `8ffcefb`。

```text
[OVERVIEW]
  OK | status
  KingbaseES V009R002C016 | primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:40:44Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[INST.INFO]
  version         V009R002C016
  data_directory  /data/kingbase/data
  port            54321
  start_time      2026-11-29 09:11:19  (up 6h 29m)
  connections     6 / 97  (max_connections 100 - superuser_reserved 3)
[INST.DOWNSTREAMS]
  1
  name   address      state      sync
  node2  <lab-ip>  streaming  async
[INST.UPSTREAM]
  not_applicable  (primary)
[INST.DATABASES]
  5, total 26 GB
  oneta_demo  26 GB
  test        17 MB
  esrep       17 MB
  kingbase    16 MB
  security    16 MB
[INST.DISK  (FILESYSTEM OF DATA_DIRECTORY)]
  used  31 GB / 128 GB  (24%)
...
```

实验室为 2c4g VM，压力为 4 个限速客户端、28 秒；未写满磁盘、耗尽连接、制造大规模锁风暴、长时 soak、真实回卷或授权过期。这些分支仍为 not_run 或 L1/L2_only；system 账号注入不能替代独立的 S7 权限矩阵。

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 连接耗尽/普通用户无法连接 | 检查连接上限与会话来源，再用 `kbdiag sessions` 分析占用 |
| 备库没有接收 WAL | `kbdiag ha repl` 检查 receiver、状态和 last message |
| 磁盘空间紧张 | `kbdiag space` 查看数据目录、WAL 和表空间所在文件系统 |
| 数据库/复制摘要异常 | 分别用 `kbdiag ha`、`kbdiag wal` 深入检查 |
