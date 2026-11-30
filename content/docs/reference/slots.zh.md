---
title: "slots：诊断实战卡"
description: "查看槽总览或单槽消费者：保留 WAL、xmin 和 catalog_xmin；作用域是当前连接实例。"
weight: 150
---

> 历史证据保留原始命令名、operation ID、PID 和计数；其中旧入口不是当前推荐用法。当前规范用法见第 2 节；JSON operation ID 保持兼容。没有重跑的分支不会因页面改名升级为通过。

## 1. 什么时候敲它（场景与边界）

查看槽总览或单槽消费者：保留 WAL、xmin 和 catalog_xmin；作用域是当前连接实例。

## 2. 高频用法（直接复制）

```bash
kbdiag slots
kbdiag slots repmgr_slot_2
kbdiag slots --json
```

## 3. 背后执行的 SQL 与生产影响

读取复制槽及消费者/会话证据。不活动槽即使无消费者也可能保留 WAL；xmin 可能阻碍 vacuum。命令不删除槽，单槽深钻深度仍以 Batch C 验收为准。

## 4. 输出怎么看与双版本验证矩阵

先确认输出显示的连接数据库，再读当前节点角色、上/下游状态、同步候选数、LSN 差和槽。延迟值只描述采样数据，没有统一故障阈值；`not_applicable` 表示角色不适用，不等于采集失败。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S5 真实不活动槽注入 WARN/1，已清理恢复；单槽深钻验收仍属 Batch C。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 保留此前槽列表 smoke；未新增备库槽故障或逻辑槽 catalog_xmin 注入。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S5 真实不活动槽注入 WARN/1，已清理恢复；单槽深钻验收仍属 Batch C。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 保留此前槽列表 smoke；未新增备库槽故障或逻辑槽 catalog_xmin 注入。 |


### 4.1 实采证据

以下为 2026-11-29 实验室原始脱敏摘录，代码基线 `ca116f2`（含 `a5ecce8` 与 `8ffcefb`）。只列本域的采集，不把其他命令或主库注入算作当前节点通过；未提供的分支保留 not_run / L1/L2_only。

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

### 历史补充：slots

采集于 2026-09-27（UTC+08），本地 KingbaseES V008R006C009B0014 主节点和备节点，数据库 `test`。工具是 Go 版源码提交 `93bf65d` 编译的 `~/kbdiag`（linux/amd64 静态二进制）。这是测试环境实测，不代表生产环境验收。WARN 的例子由故障注入脚本造出来：它暂停（SIGSTOP）备库的 WAL 接收进程，过了 `wal_sender_timeout`（这里是 30 秒）后主库上的槽变成不活跃，和备库挂掉时一样。数值只属于本次采样。

### 用法

```text
kbdiag slots [--json]
```

没有自己的参数。连接参数和 [`session`]({{< relref "/docs/reference/session" >}}) 相同。

### 正常

```bash
~/kbdiag slots
echo EXIT_CODE=$?
```

```text
slots  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-09-27T13:34:45+08:00)

slots: 1
  name           type      active            retained  xmin  xmin age  restart_lsn
  repmgr_slot_2  physical  yes (pid 903372)  0 bytes   6342  0         0/A42EE580
EXIT_CODE=0
```

- `active` 说明有没有人在消费这个槽，以及是哪个进程（这里是到备库的 walsender）。
- `retained` 是这个槽让实例保留的 WAL 量，按 1024 进位，和 `pg_size_pretty` 一致。主库上从当前 WAL 位置算，备库上从回放位置算。
- `xmin` 是这个槽要求实例保留的最老事务号。这个物理槽的 xmin 来自备库的 `hot_standby_feedback`。`xmin age` 是它落后当前事务号多少。
- 逻辑槽还可能带 `catalog_xmin`，它压着系统表的 vacuum。只有某个槽带它时才出现这一列。（实验环境是 `wal_level=replica`，没有逻辑槽。）

备库自己没有槽时：

```bash
~/kbdiag slots
echo EXIT_CODE=$?
```

```text
slots  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-09-27T13:37:21+08:00)

slots: 0
EXIT_CODE=0
```

### 不活跃的槽

```bash
~/kbdiag slots
echo EXIT_CODE=$?
```

```text
slots  WARN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-09-27T13:37:55+08:00)

[WARN] slot.inactive  replication slot repmgr_slot_2 is inactive, retaining 216 bytes WAL, xmin 6354 holding back the vacuum horizon
  verify: kbdiag status  # run on this slot's downstream node (usually a standby): if it cannot connect, the node is down; inst.upstream with no receiver or not streaming means it is not receiving WAL; if it shows streaming, run it again after 10-20s: a last_msg that keeps growing means the receiver is stuck

slots: 1
  name           type      active  retained   xmin  xmin age  restart_lsn
  repmgr_slot_2  physical  no      216 bytes  6354  0         0/A42FF338
EXIT_CODE=1
```

- 不活跃的槽没人消费，却照样保留 WAL；带 `xmin` 的还会让 VACUUM 清不掉旧的行版本。不活跃本身就是那条线，所以没有时间阈值，也没有参数。
- 报 WARN 而不是 FAIL：业务照常。危害（WAL 撑满磁盘、表膨胀、没有跟得上的备库）是以后的事。
- 刚注入完几乎没保留什么 WAL，真出故障时它会一直涨。
- repmgr 重启备库的那几秒，槽也会不活跃，同样会报。
- 只有确认下游真的不要了才删槽。kbdiag 不会替你删。

### 按 verify 行往下查

`verify` 行让你到这个槽的下游节点上跑 `kbdiag status`，通常是备库（备库也可以有自己的下游）。在被暂停的备库上：

```bash
~/kbdiag status
echo EXIT_CODE=$?
```

```text
status  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-09-27T13:37:55+08:00)

inst.info
  version         V008R006C009B0014
  data_directory  /home/kingbase/cluster/install/kingbase/data
  port            54321
  start_time      2026-09-23 15:44:58  (up 3d 21h)
  connections     3 / 97  (max_connections 100 - superuser_reserved 3)

inst.upstream
  status    streaming
  upstream  192.168.105.10:54321
  slot      repmgr_slot_2
  last_msg  44s ago

inst.downstreams: 0

inst.databases: 5, total 382 MB
  test      325 MB
  esrep      15 MB
  kingbase   14 MB
  mydb       14 MB
  security   14 MB

inst.disk  (filesystem of data_directory)
  used   12 GB / 199 GB  (6%)
  free  187 GB
EXIT_CODE=0
```

WAL 接收进程仍显示 `streaming`，因为被暂停的进程不会改自己的状态。照注释说的，隔 10–20 秒再跑一次：

```bash
~/kbdiag status
echo EXIT_CODE=$?
```

```text
status  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-09-27T13:38:11+08:00)

inst.info
  version         V008R006C009B0014
  data_directory  /home/kingbase/cluster/install/kingbase/data
  port            54321
  start_time      2026-09-23 15:44:58  (up 3d 21h)
  connections     3 / 97  (max_connections 100 - superuser_reserved 3)

inst.upstream
  status    streaming
  upstream  192.168.105.10:54321
  slot      repmgr_slot_2
  last_msg  1m 0s ago

inst.downstreams: 0

inst.databases: 5, total 382 MB
  test      325 MB
  esrep      15 MB
  kingbase   14 MB
  mydb       14 MB
  security   14 MB

inst.disk  (filesystem of data_directory)
  used   12 GB / 199 GB  (6%)
  free  187 GB
EXIT_CODE=0
```

`last_msg` 从 44 秒涨到 1 分钟：接收进程卡住了。status 不判 `last_msg`，因为空闲的主库每 `wal_receiver_status_interval`（默认 10 秒）才发一条消息。如果节点根本连不上，说明它挂了；如果 `inst.upstream` 没有接收进程或者不是 `streaming`，status 会报 WARN。

### 退出码

| 退出码 | 含义 |
|---|---|
| 0 | OK |
| 1 | WARN：有不活跃的槽 |
| 3 | UNKNOWN：数据没采到 |
| 64 | 用法错误 |
| 69 | 连不上数据库 |

[返回使用手册]({{< relref "/docs/reference" >}})

## 5. 看到异常下一步做什么

到消费者节点运行 kbdiag repl，再对照 kbdiag wal、kbdiag txn，并与负责人核对保留用途。
