---
title: "maint：维护总览、vacuum 与 freeze"
description: "检查 autovacuum、表级维护线索和数据库级事务号年龄。"
weight: 190
---

> **实测基线（2026-11-29）**：V8/V9 已完成 S1–S6、S8、S9 真实注入与受控压力；S7 权限/兼容矩阵见同日独立只读验证。第 4 节按节点标明范围，主库注入不算作备库注入。摘录保留真实 PID/计数，敏感值已脱敏；时间点数据不是固定阈值。

---

## 1. 什么时候敲它（场景与边界）

`kbdiag maint` 汇总维护风险；`maint vacuum` 检查当前库表级死元组、autovacuum 触发线和运行中 vacuum；`maint freeze` 检查各数据库事务号年龄及冻结阈值。两者范围不同：vacuum 可按 schema 过滤表，freeze 保留实例内数据库级年龄概览，表证据可按 schema 过滤。

命令只诊断，不会自动执行 VACUUM 或冻结。年龄/死元组是需要核对的信号，不能单独证明膨胀或根因。

---

## 2. 高频用法（直接复制）

```bash
kbdiag maint
kbdiag maint vacuum
kbdiag maint vacuum --schema app --schema public
kbdiag maint vacuum --limit 20
kbdiag maint freeze
kbdiag maint freeze --schema app
```

`--schema` 可重复用于表级 vacuum 检查。`maint freeze --schema app` 只限定表证据，数据库级年龄不按 schema 过滤；`--limit` 控制展示，不应误认为只检查了这些数据库。

---

## 3. 背后执行的 SQL 与生产影响

vacuum 读取当前库统计、表选项、维护设置及 progress 视图；统计是节点本地的，备库上相关数据会标为 `not_applicable`。schema 过滤应用于表级检查。

freeze 读取数据库级 freeze age、服务器阈值与当前库表证据；`--schema` 只过滤表，不过滤数据库视界。V9 的事务号可能为 64 位；工具按服务端探测能力处理，不应按 V8 的 32 位范围推断 V9 回卷年龄。全程只读，不会发起维护操作。

---

## 4. 输出怎么看与双版本验证矩阵

vacuum 触发线基于 threshold、scale factor 和估算行数，表选项可覆盖默认值；过线且 autovacuum 开启只是 due，不代表它已失效。freeze 将数据库 age 与服务器停止/冻结阈值对照；遇到高龄还需查旧事务、prepared 事务和复制槽 xmin。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S4：UPDATE/DELETE 后禁用表级 autovacuum，仅目标出现 vacuum.table_disabled WARN/1，诱饵不误报；限定 schema 的 freeze OK/0；清理后 OK/0。V8 为 4 字节 xid。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 保留此前 freeze smoke；vacuum/autovacuum 本地统计为 not_applicable；未模拟回卷或改动高位 xid 计数器。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S4：UPDATE/DELETE 后禁用表级 autovacuum，仅目标出现 vacuum.table_disabled WARN/1，诱饵不误报；限定 schema 的 freeze OK/0；清理后 OK/0。V9 为 8 字节 xid，明确不套用 PG12 的 32 位 stop limit。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 保留此前 freeze smoke；vacuum/autovacuum 本地统计为 not_applicable；未模拟回卷或改动高位 xid 计数器。 |


### 4.1 真实输出示例与证据范围

来源为本机 `/tmp/kbdiag-live-examples/v8/` 与 `v9/` 的干净捕获；已核对 text/JSON/退出码。代码合并基线为 `ca116f2`（包含 `a5ecce8` 与 `8ffcefb`）。片段只截取相关段落；未重新编造数值，也未将未注入的分支改成通过。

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

**V9 实采摘录** — `v9/s4-freeze.txt`，代码 `8ffcefb`。

```text
[OVERVIEW]
  OK | freeze
  KingbaseES V009R002C016 | primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:32:05Z | db=test
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[LIMITS]
  autovacuum_freeze_max_age            10000000000
  autovacuum_multixact_freeze_max_age  20000000000
  xid stop limit                       64-bit xid (32-bit PG12 stop limit not applicable)
```

维护总览不等于逐表 vacuum 检查；禁用目标由 maint vacuum 诊断，诱饵不误报。maint freeze --schema 只限定表证据，数据库视界仍覆盖实例。V9 实际 xid 尚小：64 位类型/输出已实测，高位 xid 与回卷边界仍为 L1/L2_only。

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 表超过 autovacuum 触发线 | 检查表级 reloptions、全局设置和 vacuum progress |
| autovacuum 被禁用 | 核实是否为有意配置，并评估恢复窗口；不要让工具自动修改 |
| 数据库 freeze age 接近阈值 | `kbdiag txn`、`kbdiag slots` 查找持有 xmin 的事务/槽 |
| 备库维护统计不可用 | 到主库运行表级 vacuum 诊断 |
