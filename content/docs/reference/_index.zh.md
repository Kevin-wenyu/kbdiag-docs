---
title: "命令实战卡"
description: "17 个规范命令、六组入口，每个命令一张双语实战卡。"
weight: 10
---

锁定的显式命令树共有 **17** 个规范顶层命令（2 + 4 + 1 + 4 + 2 + 4）。每卡包含五节：场景与作用域、用法、SQL/影响、证据与矩阵、下一步。旧 URL 重定向到规范卡；隐藏 CLI 别名与稳定 JSON operation ID 不再新增侧边栏页面。

## 总入口 {#group-0}

| 命令 | 用途 / 深钻 |
|---|---|
| [`status`]({{< relref "/docs/reference/status" >}}) | 登机第一眼：身份、角色、连接与覆盖 |
| [`check`]({{< relref "/docs/reference/check" >}}) | 九域有界巡检；check --html patrol.html |

## 运行与并发 {#group-1}

| 命令 | 用途 / 深钻 |
|---|---|
| [`session`]({{< relref "/docs/reference/session" >}}) | session <pid>；session waits |
| [`lock`]({{< relref "/docs/reference/lock" >}}) | lock <pid>；lock --tree；lock --table <table> |
| [`txn`]({{< relref "/docs/reference/txn" >}}) | 事务视界；txn --xid=<id>；txn --gid=<gid> |
| [`progress`]({{< relref "/docs/reference/progress" >}}) | 正在运行的 VACUUM、CREATE INDEX、CLUSTER、CHECKPOINT 阶段 |

## 工作负载 {#group-2}

| 命令 | 用途 / 深钻 |
|---|---|
| [`sql`]({{< relref "/docs/reference/sql" >}}) | sql top；sql show --id=<int64>；累计统计 |

## 存储与对象 {#group-3}

| 命令 | 用途 / 深钻 |
|---|---|
| [`space`]({{< relref "/docs/reference/space" >}}) | 本地文件系统、WAL、数据库、表空间总账 |
| [`object`]({{< relref "/docs/reference/object" >}}) | object summary；object table/index/seq [name] |
| [`vacuum`]({{< relref "/docs/reference/vacuum" >}}) | 当前库死元组与 autovacuum；--schema |
| [`freeze`]({{< relref "/docs/reference/freeze" >}}) | 全实例库龄与当前库表龄 |

## 持久化与刷盘 {#group-4}

| 命令 | 用途 / 深钻 |
|---|---|
| [`wal`]({{< relref "/docs/reference/wal" >}}) | WAL 位置、体积、保留原因；wal archive |
| [`checkpoint`]({{< relref "/docs/reference/checkpoint" >}}) | 检查点、bgwriter 与后端写脏页计数 |

## 复制与实例 {#group-5}

| 命令 | 用途 / 深钻 |
|---|---|
| [`repl`]({{< relref "/docs/reference/repl" >}}) | 本节点内核流复制、同步状态与差距 |
| [`slots`]({{< relref "/docs/reference/slots" >}}) | 复制槽与消费者；slots <name> |
| [`cluster`]({{< relref "/docs/reference/cluster" >}}) | 外部 repmgr 拓扑；默认连接 esrep |
| [`server`]({{< relref "/docs/reference/server" >}}) | 实例摘要；server params；server license |

## 连接与证据

用 `--host`、`-p`、`-d`、`-U` 选择目标，密码来自 PGPASSWORD 或 ~/.pgpass。`--json` 提供稳定结构化证据；`--debug` 提供 probe 元数据，不含绑定值或凭据。退出码：0 OK、1 WARN、2 FAIL、3 UNKNOWN、64 用法错误、69 连接失败。

历史真实采集保留原始 CLI 名称与计数，当前用法统一使用规范树。各节点矩阵区分 smoke、真实故障注入与未测边界，页面改名不等于重新实测。
