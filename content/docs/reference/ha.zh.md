---
title: "ha：高可用总览与复制"
description: "查看复制、槽和 repmgr 集群元数据，并核实当前连接库。"
weight: 185
---

> **实测基线（2026-11-29）**：V8/V9 已完成 S1–S6、S8、S9 真实注入与受控压力；S7 权限/兼容矩阵见同日独立只读验证。第 4 节按节点标明范围，主库注入不算作备库注入。摘录保留真实 PID/计数，敏感值已脱敏；时间点数据不是固定阈值。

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
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S5：inactive slot 为 WARN/1；无 repmgrd identity 时，唯一 active primary/恢复角色 fallback 为 OK/0；已删除槽并恢复。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; S5：真实暂停回放触发 repl.replay_paused WARN/1；已 resume 并恢复 OK；未做提升、网络分区或同步切主注入。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S5：inactive slot 为 WARN/1；无 repmgrd identity 时，唯一 active primary/恢复角色 fallback 为 OK/0；已删除槽并恢复。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; S5：真实暂停回放触发 repl.replay_paused WARN/1；已 resume 并恢复 OK；未做提升、网络分区或同步切主注入。 |


### 4.1 真实输出示例与证据范围

来源为本机 `/tmp/kbdiag-live-examples/v8/` 与 `v9/` 的干净捕获；已核对 text/JSON/退出码。代码合并基线为 `ca116f2`（包含 `a5ecce8` 与 `8ffcefb`）。片段只截取相关段落；未重新编造数值，也未将未注入的分支改成通过。

**V8 实采摘录** — `v8/s5-slots.txt`，代码 `a5ecce8`。

```text
[OVERVIEW]
  WARN | slots
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:34:38Z
[FINDINGS]
  WARN slot.inactive: replication slot kbdiag_w2_slot is inactive, retaining no WAL
[SLOTS]
  2
  name            type      active          retained  xmin  xmin age  restart_lsn
  kbdiag_w2_slot  physical  no              -         -     -         -
  repmgr_slot_2   physical  yes (pid 1793)  0 bytes   1674  0         0/9943728
```

**V9 实采摘录** — `v9/s5-slots.txt`，代码 `8ffcefb`。

```text
[OVERVIEW]
  WARN | slots
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:32:19Z
[FINDINGS]
  WARN slot.inactive: replication slot kbdiag_w2_slot is inactive, retaining no WAL
[SLOTS]
  2
  name            type      active          retained  xmin  xmin age  restart_lsn
  kbdiag_w2_slot  physical  no              -         -     -         -
  repmgr_slot_2   physical  yes (pid 2348)  0 bytes   1696  0         10/3B463F20
```

**V9 实采摘录** — `v9/s5-repl.txt`，代码 `8ffcefb`。

```text
[OVERVIEW]
  WARN | repl
  standby | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:32:20Z
[FINDINGS]
  WARN repl.replay_paused: WAL replay is paused on this standby (sys_wal_replay_pause()): queries still run, but it
    falls further behind, and a failover would first have to replay everything received
[UPSTREAM]
  status    streaming
  upstream  <lab-ip>:54321
  slot      repmgr_slot_2
  last_msg  7s ago
[REPLAY]
  received                   10/3B463F20
  replayed                   10/3B463F20  (caught up with what was received)
  last replayed transaction  9s ago
  paused                     yes
[DOWNSTREAMS]
  0
```

**V8 实采摘录** — `v8/s5-cluster.txt`，代码 `a5ecce8`。

```text
[IDENTIFICATION]
  local identification: recovery role=primary matched the single active primary in repmgr.nodes (fallback; no repmgrd
    ID/primary_slot_name match)
[NODES]
  2  (repmgr metadata in database esrep)
  id  name   type     upstream  active  priority  location  slot
  1   node1  primary  -         yes     100       default   repmgr_slot_1
  2   node2  standby  node1     yes     100       default   repmgr_slot_2
  this node is node1: repmgr says primary, the database is a primary
  attached here: node2
```

实验室为 2c4g VM，压力为 4 个限速客户端、28 秒；未写满磁盘、耗尽连接、制造大规模锁风暴、长时 soak、真实回卷或授权过期。这些分支仍为 not_run 或 L1/L2_only；system 账号注入不能替代独立的 S7 权限矩阵。

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 备库未 streaming 或上次回复过旧 | `kbdiag ha repl` 核对 receiver、LSN 和延迟，再检查节点日志 |
| 同步候选数不足/配置降级 | 核实在线备库与 `repmgrd`；切勿假定自动恢复角色已完成 |
| 槽保留 WAL | `kbdiag ha slots` 识别槽与 xmin，再确认消费者状态 |
| cluster 看不到 repmgr 元数据 | 核对 `db=`，必要时用 `-d esrep` 重跑 |
