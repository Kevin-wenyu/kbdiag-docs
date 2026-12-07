---
title: "命令手册"
description: "按运维场景分组的 18 个诊断命令。"
weight: 10
---

`kbdiag` 提供 **18** 个顶层命令，按排障工作流分为七组（与 `kbdiag --help` 一致）。旧版本扁平命令路径仍作为隐藏兼容别名保留；完整参数列表见[命令与参数速查]({{< relref "/docs/cli-reference" >}})。

<!-- GENERATED:CLI-GROUPS-ZH:START -->
## 总入口 {#group-0}

| 命令 | 入口与说明 |
|---|---|
| [`status`]({{< relref "/docs/reference/status" >}}) | Show what this instance is and whether its basics hold: role, replication, connections, sizes, disk [both] |

## 运行与并发 {#group-1}

| 命令 | 入口与说明 |
|---|---|
| [`session`]({{< relref "/docs/reference/session" >}}) | `session waits` — List sessions or inspect one PID; wait summary [triage] |
| [`lock`]({{< relref "/docs/reference/lock" >}}) | List lock waits and their direct blockers [triage] |
| [`txn`]({{< relref "/docs/reference/txn" >}}) | List open transactions and prepared (2PC) ones, or drill down by --xid/--gid [triage] |
| [`progress`]({{< relref "/docs/reference/progress" >}}) | How far running VACUUM, CREATE INDEX, CLUSTER / VACUUM FULL and CHECKPOINT have got [triage] |

## 工作负载 {#group-2}

| 命令 | 入口与说明 |
|---|---|
| [`sql`]({{< relref "/docs/reference/sql" >}}) | `sql top`; `sql show [signed-int64]` — Cumulative SQL statistics; defaults to top [both] |
| [`profile`]({{< relref "/docs/reference/profile" >}}) | Sample bounded 1s deltas of database counters, WAL rate, and wait events [triage] |

## 存储与对象 {#group-3}

| 命令 | 入口与说明 |
|---|---|
| [`space`]({{< relref "/docs/reference/space" >}}) | Show where the space goes: filesystems, WAL, databases, tablespaces [both] |
| [`object`]({{< relref "/docs/reference/object" >}}) | `object summary`; `object table [name]`; `object index [name]`; `object seq [name]` — Inventory and diagnose database objects [both] |
| [`vacuum`]({{< relref "/docs/reference/vacuum" >}}) | Which tables have the most dead tuples, whether autovacuum will clean them, and what is vacuuming now [triage] |
| [`freeze`]({{< relref "/docs/reference/freeze" >}}) | How far each database is from transaction ID wraparound; the oldest tables of this one [both] |

## 持久化与刷盘 {#group-4}

| 命令 | 入口与说明 |
|---|---|
| [`wal`]({{< relref "/docs/reference/wal" >}}) | `wal archive` — Where WAL is, how much sys_wal holds, and what keeps it: settings, slots, archiving [triage] |
| [`checkpoint`]({{< relref "/docs/reference/checkpoint" >}}) | The last checkpoint, timed vs requested checkpoints, who writes dirty buffers, and the settings [both] |

## 复制与实例 {#group-5}

| 命令 | 入口与说明 |
|---|---|
| [`repl`]({{< relref "/docs/reference/repl" >}}) | Replication from this node's side: each standby's lag and the synchronous settings on a primary; receive and replay on a standby [triage] |
| [`slots`]({{< relref "/docs/reference/slots" >}}) | List replication slots or inspect one slot in detail; flag inactive or WAL-lost ones [triage] |
| [`cluster`]({{< relref "/docs/reference/cluster" >}}) | repmgr's view of the cluster (nodes, roles, upstreams, latest events), checked against this node; connects to database esrep unless -d is given [triage] |
| [`server`]({{< relref "/docs/reference/server" >}}) | `server params`; `server license` — Instance configuration and license [inventory] |

## 综合巡检 {#group-6}

| 命令 | 入口与说明 |
|---|---|
| [`check`]({{< relref "/docs/reference/check" >}}) | Bounded health check: fatal findings first, with explicit domain coverage [both] |
<!-- GENERATED:CLI-GROUPS-ZH:END -->

## 连接参数与退出码

使用 `-h`/`--host`、`-p`、`-d`、`-U`、`-W`/`--password` 和 `--sslmode` 指定目标实例（优先级：显式参数 > `KINGBASE_*` > `PG*` > 默认值；密码来自 `-W`、`KINGBASE_PASSWORD`、`PGPASSWORD` 或 `~/.pgpass`），查看帮助请用 `--help`。`--json` 输出结构化 JSON 结果。

退出码：`0` OK、`1` WARN、`2` FAIL、`3` UNKNOWN、`64` 用法错误、`69` 连接失败。
