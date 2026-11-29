---
title: "status：实例第一眼总览"
description: "快速查看角色、复制、启动时间、连接、数据库大小与本机磁盘。"
weight: 5
---

> **证据基线**：已在 barn 的 KES V8/V9 主备节点完成命令 smoke test；精确 build、实测范围和未覆盖分支见第 4 节。仅将明确列出的命令路径标为 `passed`；未覆盖场景仍为 `L1/L2_only` 或 `not_applicable`。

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
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; 实机 `status` smoke test 通过（exit 0）；`--json status` 可解析，`--debug status` 输出 identify/probe 元数据。未注入普通用户无法连接或备库停止接收 WAL 的场景（`L1/L2_only`）。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 实机 `status` smoke test 通过（exit 0）；`--json status` 可解析，`--debug status` 输出 identify/probe 元数据。未注入普通用户无法连接或备库停止接收 WAL 的场景（`L1/L2_only`）。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; 实机 `status` smoke test 通过（exit 0）。未注入普通用户无法连接或备库停止接收 WAL 的场景（`L1/L2_only`）。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 实机 `status` smoke test 通过（exit 0）。未注入普通用户无法连接或备库停止接收 WAL 的场景（`L1/L2_only`）。 |
| 远程磁盘 probe | `not_applicable` | 无法读取目标主机本地 statfs。 |

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 连接耗尽/普通用户无法连接 | 检查连接上限与会话来源，再用 `kbdiag sessions` 分析占用 |
| 备库没有接收 WAL | `kbdiag ha repl` 检查 receiver、状态和 last message |
| 磁盘空间紧张 | `kbdiag space` 查看数据目录、WAL 和表空间所在文件系统 |
| 数据库/复制摘要异常 | 分别用 `kbdiag ha`、`kbdiag wal` 深入检查 |
