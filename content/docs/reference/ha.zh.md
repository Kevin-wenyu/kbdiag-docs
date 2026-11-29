---
title: "ha：高可用总览与复制"
description: "查看复制、槽和 repmgr 集群元数据，并核实当前连接库。"
weight: 185
---

> **证据基线**：已在 barn 的 KES V8/V9 主备节点完成命令 smoke test；精确 build、实测范围和未覆盖分支见第 4 节。仅将明确列出的命令路径标为 `passed`；未覆盖场景仍为 `L1/L2_only` 或 `not_applicable`。

---

## 1. 什么时候敲它（场景与边界）

`kbdiag ha` 汇总高可用状态；`ha repl` 看复制状态与延迟，`ha slots` 看复制槽，`ha cluster` 看 repmgr 节点、事件及数据库角色交叉核对。它只连接一个数据库，不探测其他节点是否可连接。

`ha cluster` 默认优先连接 `esrep`；实际连接数据库会在输出中明确显示。若 repmgrd 未运行且主库处于同步降级，恢复角色回退会受保护：先确认状态与预期角色，不能把一次检测当作自动切主/修复。

---

## 2. 高频用法（直接复制）

```bash
kbdiag ha
kbdiag ha repl
kbdiag ha slots
kbdiag ha cluster
kbdiag -d esrep ha cluster
```

需要时用 `-d` 指定 repmgr 元数据所在库；未指定时检查工具实际选择的连接库及报告中的 `db=`，不要假设一定连到 `esrep`。

---

## 3. 背后执行的 SQL 与生产影响

各子命令只读实例复制视图、复制槽和 repmgr 元数据；主库/备库适用的 probe 不同，角色不适用的数据标为 `not_applicable`。节点能否从本机网络连接无法由单库连接证明。

集群同步配置诊断在本机读取 repmgr 配置，并与服务器当前 `synchronous_standby_names` 和节点状态对照。repmgrd 不运行时，工具会提示核实恢复角色与服务状态；不会声称已恢复或自动提升备库。

---

## 4. 输出怎么看与双版本验证矩阵

先确认输出显示的连接数据库，再读当前节点角色、上/下游状态、同步候选数、LSN 差和槽。延迟值只描述采样数据，没有统一故障阈值；`not_applicable` 表示角色不适用，不等于采集失败。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; 实机 `ha`、`ha repl`、`ha slots`、`ha cluster` 通过（exit 0）；`ha cluster` 显示 `db=esrep`。`repmgrd` inactive 时，主库 fallback 根据唯一 active primary 识别 node1。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 实机 `ha`、`ha repl`、`ha slots`、`ha cluster` 通过（exit 0）；`ha cluster` 显示 `db=esrep`。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; 实机 `ha`、`ha repl`、`ha slots`、`ha cluster` 通过（exit 0）；`ha cluster` 显示 `db=esrep`。`repmgrd` inactive 时，主库 fallback 根据唯一 active primary 识别 node1。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 实机 `ha`、`ha repl`、`ha slots`、`ha cluster` 通过（exit 0）；`ha cluster` 显示 `db=esrep`。 |

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 备库未 streaming 或上次回复过旧 | `kbdiag ha repl` 核对 receiver、LSN 和延迟，再检查节点日志 |
| 同步候选数不足/配置降级 | 核实在线备库与 `repmgrd`；切勿假定自动恢复角色已完成 |
| 槽保留 WAL | `kbdiag ha slots` 识别槽与 xmin，再确认消费者状态 |
| cluster 看不到 repmgr 元数据 | 核对 `db=`，必要时用 `-d esrep` 重跑 |
