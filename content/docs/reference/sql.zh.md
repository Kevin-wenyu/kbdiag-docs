---
title: "sql：累计统计与单条画像"
description: "按累计资源消耗筛选 SQL，并按有符号 queryid 查询画像。"
weight: 175
---

> **实测基线（2026-11-29）**：V8/V9 已完成 S1–S6、S8、S9 真实注入与受控压力；S7 权限/兼容矩阵见同日独立只读验证。第 4 节按节点标明范围，主库注入不算作备库注入。摘录保留真实 PID/计数，敏感值已脱敏；时间点数据不是固定阈值。

---

## 1. 什么时候敲它（场景与边界）

用 `kbdiag sql top` 找累计调用、耗时、I/O 或临时块突出的语句，再用 `kbdiag sql show --id=<int64>` 查看某个 queryid 的累计画像。queryid 是有符号 64 位整数，可能为负数。

统计按 `(dbid, userid, queryid)` 保留身份。相同 queryid 在不同数据库/用户下会分别显示，不会盲目合并。统计累计到统计重置，重置时间可能未知；不代表当前瞬时负载。

---

## 2. 高频用法（直接复制）

```bash
kbdiag sql top --by=time
kbdiag sql top --by=calls --sql-db=appdb --sql-user=reader --limit=20
kbdiag sql top --by=io
kbdiag sql show --id=-1234567890123456789
kbdiag sql show --id=123 --sql-db=appdb --sql-user=reader
```

`--by` 可按 time、mean、calls、io、temp 排序；`--sql-db` 与 `--sql-user` 是统计数据过滤器，与连接参数 `-d`、`-U` 不同。`show` 可用同样过滤器区分同 queryid 的身份。

---

## 3. 背后执行的 SQL 与生产影响

读取当前数据库安装的 `sys_stat_statements` 视图及必要的活动会话视图；不扫描业务表、不执行语句，也**绝不自动在线 EXPLAIN**。`--debug` 可查看查询模板、变体、行数与耗时。

只有能力探测确认 `sys_stat_activity.queryid` 存在时才按 queryid 关联活动会话。V9 可在该能力存在时关联；V8 没有该列时明确显示 `unavailable`，不会用 SQL 文本相等来假装关联。查看执行计划需在获批环境由 DBA 手工执行。

---

## 4. 输出怎么看与双版本验证矩阵

`top` 是累计画像，不是某条语句当前正在运行的证明。`show` 中每个 `(dbid, userid, queryid)` 独立成组；活动会话列表是采样时刻的快照。查询文本可能因权限被遮蔽。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S6：临时开启 tracking，按 test/system 过滤的 top time/calls 与负 queryid show 均 OK/0；不自动 EXPLAIN；已恢复 none。V8 缺少 activity queryid，实时关联明确 unavailable。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 保留此前 tracking 关闭的 smoke；未在备库复测在线 statement 行或关联；V8 缺少 activity queryid，V9 能力存在不等于已验证实时匹配。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S6：临时开启 tracking，按 test/system 过滤的 top time/calls 与负 queryid show 均 OK/0；不自动 EXPLAIN；已恢复 none。V9 负 queryid 与实时 PID 关联已验证。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 保留此前 tracking 关闭的 smoke；未在备库复测在线 statement 行或关联；V8 缺少 activity queryid，V9 能力存在不等于已验证实时匹配。 |


### 4.1 真实输出示例与证据范围

来源为本机 `/tmp/kbdiag-live-examples/v8/` 与 `v9/` 的干净捕获；已核对 text/JSON/退出码。代码合并基线为 `ca116f2`（包含 `a5ecce8` 与 `8ffcefb`）。片段只截取相关段落；未重新编造数值，也未将未注入的分支改成通过。

**V8 实采摘录** — `v8/s6-show.txt`，代码 `a5ecce8`。

```text
sql.show  OK  (primary, system@local, db=test, 2026-11-29T15:36:27Z)

[PROFILE]
  +- queryid=-8055714511315704325; cumulative since statistics reset (reset time unknown)
  +- dbid=14734 userid=10 queryid=-8055714511315704325
  |  database=test user=system
  |  calls=6 total=8.06 ms mean=1.34 ms max=1.42 ms rows=6
  |  shared hit=294 read=0 temp written=0 blocks
  |  SQL: SELECT sum(i*i) FROM generate_series($1,$2) i

[ACTIVE]
  +- current active sessions; separate from cumulative counters
  +- unavailable: unavailable: sys_stat_activity.queryid capability is absent

[NEXT]
  +- kbdiag sessions; kbdiag session <pid> for a matching identity
  +- Review workload and obtain a plan in an approved environment; no online EXPLAIN is run
```

**V9 实采摘录** — `v9/s6-live-show.txt`，代码 `8ffcefb`。

```text
sql.show  OK  (primary, system@local, db=test, 2026-11-29T15:35:43Z)

[PROFILE]
  +- queryid=-7832994552598117597; cumulative since statistics reset (reset time unknown)
  +- dbid=14753 userid=10 queryid=-7832994552598117597
  |  database=test user=system
  |  calls=0 total=0.00 ms mean=0.00 ms max=0.00 ms rows=0
  |  shared hit=66 read=0 temp written=0 blocks
  |  SQL: select pg_sleep($1), $2

[ACTIVE]
  +- current active sessions; separate from cumulative counters
  +- dbid=14753 userid=10 queryid=-7832994552598117597 pid=35128 age=6.6646 wait=Timeout/SysSleep

[NEXT]
  +- kbdiag sessions; kbdiag session <pid> for a matching identity
  +- Review workload and obtain a plan in an approved environment; no online EXPLAIN is run
```

V8 unavailable 表示能力缺失，不代表活动会话为零。V9 通过 (dbid, userid, queryid) 匹配实时 PID，并用 sys_stat_activity.queryid 独立核对，不按 SQL 文本匹配。测试临时启用采集后已恢复 none，全程无自动在线 EXPLAIN。

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 累计耗时/调用突出 | 用 `sql show --id=<queryid>` 核对身份、计数和窗口 |
| 出现多个相同 queryid | 分别核对 dbid/userid，按库或用户过滤 |
| 当前有匹配活动会话 | 用 `kbdiag session <pid>` 检查等待和状态 |
| 需要执行计划 | 在获批环境由 DBA 手工 EXPLAIN；kbdiag 不自动执行 |
