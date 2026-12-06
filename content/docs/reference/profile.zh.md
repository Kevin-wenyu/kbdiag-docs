---
title: "profile：有界时间窗增量画像"
linkTitle: "profile"
description: "在有界时间窗内按秒采样 WAL 吞吐、分库指标增量与活跃等待分布。"
weight: 75
---

在短时有界窗口（`1s` 到 `60s`，默认 `10s`）内以 `1s` 步长连续采样，量化当前真实的增量吞吐、临时文件溢出、死锁与等待分布，与开机以来的累计视图互补。全程只读：仅采集轻量点位快照（`sys_stat_database`、WAL LSN、`sys_stat_activity`），绝不修改结构或参数。

## 用法

```bash
kbdiag profile                       # 默认采样 10 秒窗口
kbdiag profile --duration 30s        # 延长采样窗口（1s..60s）
kbdiag profile --duration 5s --json  # 输出结构化窗口增量与等待样本 JSON
```

## 常用参数

| 参数 | 说明 |
|---|---|
| `--duration <时长>` | 采样窗口长度（`1s` 到 `60s`，默认 `10s`；窗口超过 10s 时需配合调高 `--total-timeout`，须满足 `duration + 3s <= total-timeout`） |
| `--json` | 输出结构化 JSON（`profile.window`、`profile.db_delta`、`profile.waits`）及判定结果 |

## 判定与输出解读

- **`WARN`（`exit=1`）**：
  - 采样窗口内观测到死锁增量（`deadlocks > 0`，触发 `profile.deadlocks`）。
  - 窗口内临时文件溢出达到总计 `>= 64 MiB` 或速率 `>= 10 MiB/s`（触发 `profile.temp_spill`）。
  - 至少 `3` 个样本观测到 `Lock:*` 锁等待且最大状态持续时间（`state_age`，来自 `sys_stat_activity` 的 `now() - state_change`）`>= 10s`（触发 `profile.lock_waits`）。
- **`UNKNOWN`（`exit=3`）**：窗口未完整采集（被 `SIGINT` 中断或触及 `--total-timeout`）、采样遗漏或部分采样/WAL 探针报错、窗口期间发生主备角色切换、关键统计开关关闭、分库增量失效（发生 `stats_reset` 或新建/删除库），或非监控账号无法查看他人等待事件。
- **诚实口径**：
  - `WINDOW` 明确区分 `complete`、`interrupted`（`Ctrl+C`）与 `timeout`，基于 `t0` 到最后一次有效采样的实际单调耗时计算部分增量，绝不丢弃已采数据或按计划总时长虚构速率。
  - `DATABASE DELTA` 覆盖全实例所有库（通过 `datid` 与 `stats_reset` 严格对齐校验），并注明其中包含诊断采样自身产生的查询计数。
  - `WAIT SAMPLES` 展示全实例活跃/等待采样汇总（排除 `kbdiag` 自身连接），并将空闲会话、后台进程、权限遮蔽与未跟踪会话单独计入 `counted_only`。

## 实测示例（KES V9 主库，`--duration 3s`）

```text
profile  WARN  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    2026-12-06T12:20:45Z)

WINDOW
------
  window   : 3.0s / 3.0s  (4/4 samples, complete)
  wal      : 37 kB generated (12 kB/s, primary, instance-wide)
  settings : track_activities=on, track_counts=on, track_io_timing=off

DATABASE DELTA (ALL DATABASES, INCLUDES DIAGNOSTIC QUERIES)
-----------------------------------------------------------
  database         valid  conn/pk  commit/s  rollbk    hit%  temp  deadlk  io_time
  ---------------  -----  -------  --------  ------  ------  ----  ------  -------
  kbdiag_lab_shop  yes      17/17      85.9       0  100.0%     0       0        -
  esrep            yes        4/4      13.7       0  100.0%     0       0        -
  test             yes        1/1       4.7       0  100.0%     0       0        -
  kbdiag_lab_crm   yes        1/1       2.0       0  100.0%     0       0        -

WAIT SAMPLES (INSTANCE-WIDE, EXCL. SELF)
----------------------------------------
  wait_event          state                observations  peak  max_age
  ------------------  -------------------  ------------  ----  -------
  Lock:relation       active                         20     5   9m 32s
  Client:ClientRead   idle in transaction            12     3   9m 32s
  Lock:transactionid  active                          4     1   9m 31s
  (no wait event)     active                          2     1   4h 34m
  IO:WALSync          active                          1     1       0s
  counted_only : 49 idle, 33 background

FINDINGS
--------
  [WARN] profile.lock_waits  lock waits observed in 4 samples (peak 6 sessions, max wait age 571.6s)

NEXT
----
  kbdiag -h '/tmp' -p 54321 -U 'system' -d 'test' lock --tree  # inspect active blocking chain and holders
```

## 关联命令

- [`kbdiag sql`]({{< relref "/docs/reference/sql" >}}) — 查看累计维度的 Top SQL 画像
- [`kbdiag session`]({{< relref "/docs/reference/session" >}}) — 下钻当前活跃会话明细、完整 SQL 与实时等待
- [`kbdiag lock`]({{< relref "/docs/reference/lock" >}}) — 展开窗口中捕获的锁阻塞链与持锁者
