---
title: "功能总览"
description: "按问题和作用域选择 18 个规范命令。"
weight: 20
---

先确定问题与作用域。`check` 是有界九域巡检，不是全库逐表审计。

## 总入口 {#group-0}

| 命令 | 用途 / 深钻 |
|---|---|
| [`status`]({{< relref "/docs/reference/status" >}}) | 登机第一眼：身份、角色、连接与覆盖 |
| [`check`]({{< relref "/docs/reference/check" >}}) | 九域有界巡检；`check --html ./patrol.html` |

## 运行与并发 {#group-1}

| 命令 | 用途 / 深钻 |
|---|---|
| [`session`]({{< relref "/docs/reference/session" >}}) | `session <pid>`；`session waits` |
| [`lock`]({{< relref "/docs/reference/lock" >}}) | `lock <pid>`；`lock --tree`；`lock --table <table>` |
| [`txn`]({{< relref "/docs/reference/txn" >}}) | 长事务与 2PC 视界（`--xact-warn`、`--prepared-warn`） |
| [`progress`]({{< relref "/docs/reference/progress" >}}) | 正在运行的 `VACUUM`、`CREATE INDEX`、`CLUSTER`、`CHECKPOINT` 阶段 |

## 工作负载 {#group-2}

| 命令 | 用途 / 深钻 |
|---|---|
| [`sql`]({{< relref "/docs/reference/sql" >}}) | `sql top`；`sql show --id=<int64>`；累计统计 |
| [`profile`]({{< relref "/docs/reference/profile" >}}) | 有界时间窗秒级采样（`--duration`，1s–60s） |

## 存储与对象 {#group-3}

| 命令 | 用途 / 深钻 |
|---|---|
| [`space`]({{< relref "/docs/reference/space" >}}) | 本地文件系统、WAL、数据库、表空间总账 |
| [`object`]({{< relref "/docs/reference/object" >}}) | `object summary`；`object table/index/seq [name]` |
| [`vacuum`]({{< relref "/docs/reference/vacuum" >}}) | 当前库死元组与 autovacuum；`--schema` |
| [`freeze`]({{< relref "/docs/reference/freeze" >}}) | 全实例库龄与当前库表龄 |

## 持久化与刷盘 {#group-4}

| 命令 | 用途 / 深钻 |
|---|---|
| [`wal`]({{< relref "/docs/reference/wal" >}}) | WAL 位置、体积、保留原因；`wal archive` |
| [`checkpoint`]({{< relref "/docs/reference/checkpoint" >}}) | 检查点、bgwriter 与后端写脏页计数 |

## 复制与实例 {#group-5}

| 命令 | 用途 / 深钻 |
|---|---|
| [`repl`]({{< relref "/docs/reference/repl" >}}) | 本节点内核流复制、同步状态与差距 |
| [`slots`]({{< relref "/docs/reference/slots" >}}) | 物理/逻辑复制槽、WAL 保留与 `xmin` 阻塞 |
| [`cluster`]({{< relref "/docs/reference/cluster" >}}) | 外部 repmgr 拓扑；默认连接 `esrep` |
| [`server`]({{< relref "/docs/reference/server" >}}) | 实例摘要；`server params`；`server license` |

## 作用域与解释

`session`、`lock`、`txn`、`progress`、`repl`、`slots`、`server` 面向当前连接实例；锁对象名仅解析当前库或共享对象。`object`、`vacuum` 面向当前库；`freeze` 同时展示全实例库龄与当前库表龄；`space` 含仅限本机 Unix socket 采集的文件系统证据。`cluster` 读取 repmgr 元数据库（默认为 `esrep`）。

`sql` 基于 `sys_stat_statements` 累计统计按 `(dbid, userid, queryid)` 独立排序，不是慢查询日志。`profile` 则在短时有界窗口内采样全实例 WAL、分库增量与等待事件分布。
