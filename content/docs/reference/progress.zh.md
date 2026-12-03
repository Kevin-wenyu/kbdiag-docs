---
title: "progress：长耗时维护操作进度"
linkTitle: "progress"
description: "查看正在进行的 VACUUM、CREATE INDEX、CLUSTER / VACUUM FULL 与 KES CHECKPOINT 阶段进度。"
weight: 60
---

读取全实例 `sys_stat_progress_vacuum`、`sys_stat_progress_create_index`、`sys_stat_progress_cluster` 与 `sys_stat_progress_checkpoint`；只读查询，绝不启动或中止操作。

> 进度仅代表当前阶段（如扫描块或构建阶段），不代表总剩余时间 ETA；KES V8R6/V9 无 `ANALYZE` 与 `basebackup` 进度视图。

## 用法

```bash
kbdiag progress
kbdiag progress --json
```

## 常用参数

| 参数 | 说明 |
|---|---|
| `--json` | 输出结构化 JSON（`progress.list`、`progress.checkpoint`） |

## 判定与输出解读

- **`OK`（`exit=0`）**：全部进度视图采集成功且无脱敏行；若 `CREATE INDEX CONCURRENTLY` 正在等待老事务提交，会给出 `[NEXT]` 指向 `kbdiag lock`。
- **`UNKNOWN`（`exit=3`）**：任一视图失败/超时，或非监控账号无法查看他人操作的 `phase`（`[REDACTED] progress.list.phase`）；采不全时绝不误报“无运行中操作”。

## 实测示例（KES V9 主库，80 列）

```text
progress  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, db=test,
    2026-12-02T16:02:22Z)
[RUNNING]
  1
  pid 94505  CREATE INDEX CONCURRENTLY  db=test  rel=kb_prog_day3.big  1s
    phase=waiting for old snapshots (1 waiting txns)  progress=42 / 43 blocks
    (97%)
[NEXT]
  kbdiag lock  # inspect transactions holding back waiting index build
```

## 关联命令

- [`kbdiag lock`]({{< relref "/docs/reference/lock" >}}) — `CREATE INDEX CONCURRENTLY` 卡在等待事务时排查阻塞源
- [`kbdiag vacuum`]({{< relref "/docs/reference/vacuum" >}}) — 当前库死元组与 autovacuum 开关检查
- [`kbdiag checkpoint`]({{< relref "/docs/reference/checkpoint" >}}) — 检查点触发频率、fsync 与 bgwriter 状态
