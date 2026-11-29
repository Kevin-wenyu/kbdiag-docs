---
title: "obj：对象盘点与诊断"
description: "按 schema 盘点对象，并钻取表、索引和序列。"
weight: 180
---

> **实测基线（2026-11-29）**：V8/V9 已完成 S1–S6、S8、S9 真实注入与受控压力；S7 权限/兼容矩阵见同日独立只读验证。第 4 节按节点标明范围，主库注入不算作备库注入。摘录保留真实 PID/计数，敏感值已脱敏；时间点数据不是固定阈值。

---

## 1. 什么时候敲它（场景与边界）

从 `obj` / `obj summary` 查看当前数据库对象规模，再用 `obj table [name]`、`obj index [name]`、`obj seq [name]` 钻取。可重复指定 `--schema app --schema public`；`--all-schemas` 包含所有 schema，二者不可同时使用。

默认盘点不逐对象取精确大小、不主动加对象锁。`--exact` 会对有界对象调用大小函数，可能等待锁，必须使用有限的 `--exact-budget`。表诊断提供六类线索，不替代根因分析，也不会自动 DROP INDEX。

---

## 2. 高频用法（直接复制）

```bash
kbdiag obj
kbdiag obj summary --schema app --schema public
kbdiag obj summary --all-schemas
kbdiag obj summary --schema app --exact --exact-budget 20
kbdiag obj table orders
kbdiag obj index orders_pkey
kbdiag obj seq order_id_seq
```

可省略 `summary` 使用默认摘要入口。`--schema` 可重复；精确大小只处理预算允许的对象，检查输出中的 partial/skipped 信息。

---

## 3. 背后执行的 SQL 与生产影响

默认摘要/list 读取系统目录和统计视图，不对每个对象调用大小函数，避免为精确尺寸逐表取得锁。`--exact` 会调用关系大小函数并可能等待锁，因此应先评估窗口并限制预算。

`obj table` 给出六类诊断线索：大小及 heap/index/TOAST、分区父/叶关系、vacuum/analyze 滞后与死元组比例、无效索引和零扫描（保护 PK/UNIQUE 并提示统计重置/备库影响）、HOT 更新比例、顺序扫描和 freeze/xmin 视界。它们是线索，不是确定根因；不会建议自动 DROP INDEX。

---

## 4. 输出怎么看与双版本验证矩阵

先用摘要缩小 schema 和对象范围。分区父表自身不含叶子存储；叶子大小要单独查看，避免重复加总。索引 `idx_scan=0` 可能因统计重置、观察窗口或备库本地统计造成，PK/UNIQUE 还承担约束职责。HOT 比例仅在发生更新时有定义。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S3：多 schema、父子分区、有界 exact、六项表线索、unused/invalid 索引与耗尽序列均实测；目录视图 0，耗尽序列 FAIL/2，清理后 0。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 保留此前目录与 schema 过滤 smoke；未在备库注入对象故障；备库本地索引计数不能代替主库工作负载判断。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S3：多 schema、父子分区、有界 exact、六项表线索、unused/invalid 索引与耗尽序列均实测；目录视图 0，耗尽序列 FAIL/2，清理后 0。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 保留此前目录与 schema 过滤 smoke；未在备库注入对象故障；备库本地索引计数不能代替主库工作负载判断。 |


### 4.1 真实输出示例与证据范围

来源为本机 `/tmp/kbdiag-live-examples/v8/` 与 `v9/` 的干净捕获；已核对 text/JSON/退出码。代码合并基线为 `ca116f2`（包含 `a5ecce8` 与 `8ffcefb`）。片段只截取相关段落；未重新编造数值，也未将未注入的分支改成通过。

**V8 实采摘录** — `v8/s3-partitioned.txt`，代码 `a5ecce8`。

```text
obj.tables  OK  (primary, system@local, db=test, 2026-11-29T15:34:16Z)
[OVERVIEW]
  verdict OK
  scope=current database, schemas=kb_s1
  user=system  location=local

[TABLES]  3 rows  by=size
  table            partition  self est.  subtree est.  exact  rows  live  dead  seq scans
  kb_s1.assets     parent     0 bytes    240 kB        -      2000  -     -     -
  kb_s1.assets_p1  leaf       120 kB     120 kB        -      1000  1000  0     0
  kb_s1.assets_p2  leaf       120 kB     120 kB        -      1000  1000  0     0
  partitioned filter: parent and leaf rows; parent self size is separate from subtree
```

**V9 实采摘录** — `v9/s3-partitioned.txt`，代码 `8ffcefb`。

```text
obj.tables  OK  (primary, system@local, db=test, 2026-11-29T15:39:20Z)
[OVERVIEW]
  verdict OK
  scope=current database, schemas=kb_s1
  user=system  location=local

[TABLES]  3 rows  by=size
  table         partition  self est.  subtree est.  exact  rows  live  dead  seq scans
  kb_s1.parts   parent     0 bytes    32 kB         -      199   0     0     0
  kb_s1.part_a  leaf       16 kB      16 kB         -      99    99    0     0
  kb_s1.part_b  leaf       16 kB      16 kB         -      100   100   0     0
  partitioned filter: parent and leaf rows; parent self size is separate from subtree
```

**V9 实采摘录** — `v9/s3-table.txt`，代码 `8ffcefb`。

```text
[1 SIZE / STORAGE]
  +- total=216 kB heap=168 kB indexes=40 kB TOAST=8192 bytes
  +- relation-local storage; partition leaves report their own heap/indexes/TOAST
  [NEXT] kbdiag obj tables --all-schemas; inspect partition leaves separately before summing storage

[2 VACUUM / ANALYZE]
  +- dead=0 live=1001 dead ratio=0.0%; modified since analyze=1001; vacuum=unknown/never recorded auto=unknown/never
     recorded analyze=7s ago auto=unknown/never recorded; estimates and lag alone do not prove bloat
  [NEXT] Review kbdiag maint vacuum and table statistics on the primary; check collection and last maintenance times

[3 INDEX HEALTH]
  +- invalid_idx: INVALID (!indisvalid), investigate interrupted build or validation; invalid_idx: idx_scan=0; PK/UNIQUE
     constraint guard: may enforce integrity despite zero reads; unused_idx: idx_scan=0; candidate for workload review
     only; counts since unknown reset, node-local (standby counters are unavailable)
  [NEXT] Inspect validity and constraints; zero scans alone never justify removal; verify reset window and standby role

[4 HOT UPDATES]
  +- no updates recorded; HOT ratio is undefined (not 0%)
  [NEXT] Review indexed columns and page free space/fillfactor against the actual update workload

[5 SEQUENTIAL SCANS]
  +- seq_scan=2 idx_scan=0; cumulative since unknown reset
  [NEXT] Review kbdiag sql top and workload selectivity; sequential scans can be appropriate for bulk reads

[6 FREEZE / XMIN HORIZON]
  +- frozen XID age=3; age alone does not identify the xmin holder; autovacuum_freeze_max_age=10000000000
  [NEXT] kbdiag maint freeze; kbdiag txn; inspect old transactions, prepared transactions and slot xmin before
         remediation
```

**V8 实采摘录** — `v8/s3-invalid.txt`，代码 `a5ecce8`。

```text
obj.indexes  OK  (primary, system@local, db=test, 2026-11-29T15:34:19Z)
[OVERVIEW]
  verdict OK
  scope=current database, schemas=kb_s1
  user=system  location=local

[INDEXES]  1 rows  by=size
  index             table      estimated  exact  scans  identity  status
  kb_s1.kb_invalid  kb_s1.dup  0 bytes    -      0      unique    not ready
```

**V9 实采摘录** — `v9/s3-seq.txt`，代码 `8ffcefb`。

```text
[OVERVIEW]
  FAIL | seq
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:39:28Z | db=test
[FINDINGS]
  FAIL seq.exhausted: sequence kb_s1.exhausted (bigint) is at 3, its limit is 3: nextval fails, so inserts that use it
    fail
[SEQUENCES IN TEST]
  1, most used first
  sequence         type    last  limit  used     left
  kb_s1.exhausted  bigint  3     3      100.00%  0
```

父表 self 估算为 0，subtree 等于叶分区估算之和（V8 240 KiB、V9 32 KiB）；不要再把 subtree 与叶分区相加。exact 表大小包含不同的辅助存储，不能混同页数估算。索引目录即使退出 0 也可能明确列出 invalid 行；这里耗尽序列退出 2。

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 表尺寸或分区分布异常 | `obj table <name>`，分别核对父表和叶子 |
| dead tuple 多或维护滞后 | 在主库核实统计、autovacuum 设置及维护窗口 |
| 索引无效/零扫描 | 核实约束用途、统计 reset 和主备角色；不要仅凭零扫描删除 |
| HOT 低或顺序扫描高 | 对照更新列、fillfactor、选择性和真实工作负载 |
| freeze age/xmin 可疑 | `kbdiag maint freeze` 与 `kbdiag txn`，追查旧事务/槽 |
