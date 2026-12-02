---
title: "vacuum：诊断实战卡"
description: "查看当前库死元组、autovacuum 设置与进度，可按 schema 过滤。"
weight: 100
aliases: ["/docs/reference/maint/"]
---

> 历史证据保留原始命令名、operation ID、PID 和计数；其中旧入口不是当前推荐用法。当前规范用法见第 2 节；JSON operation ID 保持兼容。没有重跑的分支不会因页面改名升级为通过。

## 1. 什么时候敲它（场景与边界）

查看当前库死元组、autovacuum 设置与进度，可按 schema 过滤。

## 2. 高频用法（直接复制）

```bash
kbdiag vacuum
kbdiag vacuum --schema app
kbdiag vacuum --limit 20
```

## 3. 背后执行的 SQL 与生产影响

读取统计、reloptions 与维护参数，绝不执行 VACUUM。死元组是估算，不能直接证明膨胀；autovacuum 开启且到期不等于故障；备库本地维护统计可能为 not_applicable。

## 4. 输出怎么看与双版本验证矩阵

vacuum 触发线基于 threshold、scale factor 和估算行数，表选项可覆盖默认值；过线且 autovacuum 开启只是 due，不代表它已失效。freeze 将数据库 age 与服务器停止/冻结阈值对照；遇到高龄还需查旧事务、prepared 事务和复制槽 xmin。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S4 UPDATE/DELETE 后禁用表级 autovacuum，仅目标出现 vacuum.table_disabled WARN/1，诱饵不误报，清理后 OK/0。 |
| KES V8 standby | `not_applicable` | `KingbaseES V008R006C009B0014`; 备库本地维护统计 not_applicable，未注入备库 vacuum 故障。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S4 UPDATE/DELETE 后禁用表级 autovacuum，仅目标出现 vacuum.table_disabled WARN/1，诱饵不误报，清理后 OK/0。 |
| KES V9 standby | `not_applicable` | `KingbaseES V009R002C016`; 备库本地维护统计 not_applicable，未注入备库 vacuum 故障。 |


### 4.1 实采证据

以下为 2026-11-29 实验室原始脱敏摘录，代码基线 `ca116f2`（含 `a5ecce8` 与 `8ffcefb`）。只列本域的采集，不把其他命令或主库注入算作当前节点通过；未提供的分支保留 not_run / L1/L2_only。

**V8 实采摘录** — `v8/s4-vacuum.txt`，代码 `a5ecce8`。

```text
[OVERVIEW]
  WARN | vacuum
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:36:15Z | db=test
[FINDINGS]
  WARN vacuum.table_disabled: table kb_s4.dead has 18000 dead tuples, past its autovacuum threshold 1250, but
    autovacuum is off for it (autovacuum_enabled=off): nothing will clean it
[SETTINGS]
  autovacuum    on  (3 workers, naptime 1m 0s)
  track_counts  on
  threshold     50 + 0.2 x reltuples
[RUNNING]
  0
[TABLES IN TEST]
  2, most dead tuples first
  table        dead   live  threshold  due  autovacuum  last autovacuum  last vacuum
  kb_s4.dead   18000  6000  1250       yes  off         never            never
  kb_s4.decoy  0      1     50         -    on          never            never
```

**V9 实采摘录** — `v9/s4-vacuum.txt`，代码 `8ffcefb`。

```text
[OVERVIEW]
  WARN | vacuum
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:32:03Z | db=test
[FINDINGS]
  WARN vacuum.table_disabled: table kb_s4.dead has 14999 dead tuples, past its autovacuum threshold 2050, but
    autovacuum is off for it (autovacuum_enabled=off): nothing will clean it
[SETTINGS]
  autovacuum    on  (3 workers, naptime 1m 0s)
  track_counts  on
  threshold     50 + 0.2 x reltuples
[RUNNING]
  0
[TABLES IN TEST]
  2, most dead tuples first
  table        dead   live  threshold  due  autovacuum  last autovacuum  last vacuum
  kb_s4.dead   14999  5001  2050       yes  off         never            never
  kb_s4.decoy  0      0     49.8       -    on          never            never
```

### 历史补充：vacuum

采集于 2026-10-07（UTC+08），本地 KingbaseES V008R006C009B0014 主节点和备节点，数据库 `test`。工具是 Go 版源码提交 `96c874f` 编译的 `~/kbdiag`（linux/amd64 静态二进制）。这是测试环境实测，不代表生产环境验收。WARN 的例子由注入脚本造出来：它建了表 `public.kbdiag_inj_dead`，设为 `autovacuum_enabled=off`，插入 10000 行再删掉 5000 行，所以表里有 5000 个没人会清的死元组。数值只属于本次采样。

### 用法

```text
kbdiag vacuum [--limit N] [--json]
```

| 参数 | 作用 |
|---|---|
| `--limit N` | 最多显示 N 张表；默认 20，`0` 表示全部 |
| `--json` | 输出 JSON |

连接参数和 [`session`]({{< relref "/docs/reference/session" >}}) 相同。`--limit` 只裁表的列表，判定覆盖所有表。`vacuum` 看的是当前连接的库（默认 `test`）。

### 主库，正常

```bash
~/kbdiag vacuum
echo EXIT_CODE=$?
```

```text
vacuum  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:20:54+08:00)

settings
  autovacuum    on  (3 workers, naptime 1m 0s)
  track_counts  on
  threshold     50 + 0.2 x reltuples

running: 0

tables in test: 98, most dead tuples first
  table                             dead  live  threshold  due  autovacuum  last autovacuum  last vacuum
  sysmac.sysmac_policy              0     0     50.2       -    on          never            never
  sysmac.sysmac_level               0     0     50.8       -    on          never            never
  sysmac.sysmac_compartment         0     0     50         -    on          never            never
  sysmac.sysmac_label               0     0     50.8       -    on          never            never
  sysmac.sysmac_policy_enforcement  0     0     50         -    on          never            never
  sysmac.sysmac_user                0     0     50         -    on          never            never
  sysmac.sysmac_obj                 0     0     50         -    on          never            never
  sysmac.sysmac_column_label        0     0     50         -    on          never            never
  sys_hm.check_type                 0     0     50.4       -    on          never            never
  sys_hm.hm_run_t                   0     0     50         -    on          never            never
  sys_hm.check_param                0     0     50.2       -    on          never            never
  sys.dual                          0     0     50.2       -    on          never            never
  sys_catalog._kingbase_loginfo     0     0     50         -    on          never            never
  public.t1                         0     0     50         -    on          never            never
  public.t_perf_test                0     0     20050      -    on          never            never
  kdb_schedule.kdb_jobagent         0     0     50         -    on          never            never
  kdb_schedule.kdb_jobclass         0     0     50         -    on          never            never
  kdb_schedule.kdb_action           0     0     50         -    on          never            never
  kdb_schedule.kdb_schedule         0     0     50         -    on          never            never
  kdb_schedule.kdb_schedule_job     0     0     50         -    on          never            never
  ... 78 more not shown (--limit 0 shows all)
EXIT_CODE=0
```

- `settings` 显示 `autovacuum` 和 `track_counts` 开没开、worker 数和 naptime，以及触发线公式（`threshold` 加上比例系数乘 `reltuples`）。
- `running` 列出正在跑的 VACUUM 和进度（进度细节见 [`progress`]({{< relref "/docs/reference/progress" >}})）。这里没有。
- `tables` 按死元组数排序。`threshold` 是这张表的 autovacuum 触发线，算法和服务器一样（用 float4，表上的 `reloptions` 会覆盖全局值）。`due` 表示死元组是否过了这条线。`autovacuum` 是这张表自己的开关。
- 列表按死元组数排序，最上面的行都是 0，所以没有表过线。每张表的 `last autovacuum never` 只说明统计重置以来 autovacuum 没轮到过它们。

### 备库

```bash
~/kbdiag vacuum
echo EXIT_CODE=$?
```

```text
vacuum  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-10-07T17:21:01+08:00)

settings
  autovacuum    on  (3 workers, naptime 1m 0s)
  track_counts  on
  threshold     50 + 0.2 x reltuples

running: not_applicable  (standby: autovacuum does not run here; run on the primary)

tables in test: not_applicable  (standby: table statistics are local to each node and stay 0 here; run on the primary)
EXIT_CODE=0
```

表统计是节点本地的，备库上全是 0，autovacuum 也不在备库上跑，所以 `running` 和 `tables` 是 `not_applicable`，设置照样展示。要看 vacuum 到主库上跑。

### 没人会清的表

```bash
~/kbdiag vacuum
echo EXIT_CODE=$?
```

```text
vacuum  WARN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:21:12+08:00)

[WARN] vacuum.table_disabled  table public.kbdiag_inj_dead has 5000 dead tuples, past its autovacuum threshold 2050, but autovacuum is off for it (autovacuum_enabled=off): nothing will clean it
  fix: VACUUM public.kbdiag_inj_dead  # connected to database test; turn autovacuum back on with ALTER TABLE ... RESET (autovacuum_enabled) unless it was turned off on purpose
  verify: kbdiag txn  # if dead tuples remain after VACUUM: the oldest transaction holding back the horizon
  verify: kbdiag slots  # or a replication slot's xmin

settings
  autovacuum    on  (3 workers, naptime 1m 0s)
  track_counts  on
  threshold     50 + 0.2 x reltuples

running: 0

tables in test: 99, most dead tuples first
  table                             dead  live  threshold  due  autovacuum  last autovacuum  last vacuum
  public.kbdiag_inj_dead            5000  5000  2050       yes  off         never            never
  sysmac.sysmac_policy              0     0     50.2       -    on          never            never
  sysmac.sysmac_level               0     0     50.8       -    on          never            never
  sysmac.sysmac_compartment         0     0     50         -    on          never            never
  sysmac.sysmac_label               0     0     50.8       -    on          never            never
  sysmac.sysmac_policy_enforcement  0     0     50         -    on          never            never
  sysmac.sysmac_user                0     0     50         -    on          never            never
  sysmac.sysmac_obj                 0     0     50         -    on          never            never
  sysmac.sysmac_column_label        0     0     50         -    on          never            never
  sys_hm.check_type                 0     0     50.4       -    on          never            never
  sys_hm.hm_run_t                   0     0     50         -    on          never            never
  sys_hm.check_param                0     0     50.2       -    on          never            never
  sys.dual                          0     0     50.2       -    on          never            never
  sys_catalog._kingbase_loginfo     0     0     50         -    on          never            never
  public.t1                         0     0     50         -    on          never            never
  public.t_perf_test                0     0     20050      -    on          never            never
  kdb_schedule.kdb_jobagent         0     0     50         -    on          never            never
  kdb_schedule.kdb_jobclass         0     0     50         -    on          never            never
  kdb_schedule.kdb_action           0     0     50         -    on          never            never
  kdb_schedule.kdb_schedule         0     0     50         -    on          never            never
  ... 79 more not shown (--limit 0 shows all)
EXIT_CODE=1
```

- finding 是 `vacuum.table_disabled`：这张表有 5000 个死元组，超过触发线 2050，但表自己设了 `autovacuum_enabled=off`，autovacuum 永远不会清它。表里 `due` 是 `yes`，`autovacuum` 是 `off`。
- 它是 WARN：死元组以后会造成膨胀，但现在什么都没坏。`fix` 是对这张表跑 `VACUUM`（名字需要时按 `quote_ident` 加引号）；跑完死元组还在，说明有东西压着视界，两条 `verify`（`kbdiag txn`、`kbdiag slots`）就是去找它。
- autovacuum 开着、只是过了线的表不报。那是 autovacuum 的正常队列，每个 naptime 轮一次；“等太久”需要一条时间线，而它没有客观的值。只在表里标 `due`。
- 这条命令的另一个 finding `vacuum.disabled`（WARN）在实验环境里没有造出来，下面按源码写：`autovacuum` 或 `track_counts` 关了，除了防回卷的 vacuum 以外，没有表会被自动清理。`fix` 是 `ALTER SYSTEM SET <那个开关> = on`，再 reload。
- `track_counts` 关着时表的 probe 是 `skipped`：计数器停了，旧值不能当成现在的。

同一张表在 [`table`]({{< relref "/docs/reference/object" >}}) 命令里怎么显示，见那一页。

### 退出码

| 退出码 | 含义 |
|---|---|
| 0 | OK |
| 1 | WARN |
| 3 | UNKNOWN：有数据没采到或看不到 |
| 64 | 参数错误 |
| 69 | 连不上数据库 |

[返回使用手册]({{< relref "/docs/reference" >}})

## 5. 看到异常下一步做什么

核对表设置和进度，再用 kbdiag txn 与 kbdiag slots 检查视界持有者，之后安排维护。
