---
title: "命令手册"
description: "按运维场景分组的 18 个诊断命令。"
weight: 10
---

`kbdiag` 提供 **18** 个顶层命令，按排障工作流分为六组。旧版本扁平命令路径仍作为隐藏兼容别名保留。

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

## 连接参数与退出码

使用 `-h`/`--host`、`-p`、`-d`、`-U`、`-W`/`--password` 和 `--sslmode` 指定目标实例（优先级：显式参数 > `KINGBASE_*` > `PG*` > 默认值；密码来自 `-W`、`KINGBASE_PASSWORD`、`PGPASSWORD` 或 `~/.pgpass`），查看帮助请用 `--help`。`--json` 输出结构化 JSON 结果。

退出码：`0` OK、`1` WARN、`2` FAIL、`3` UNKNOWN、`64` 用法错误、`69` 连接失败。
