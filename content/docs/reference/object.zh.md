---
title: "object：对象盘点与诊断"
description: "按 schema 盘点对象，并钻取表、索引和序列。"
weight: 90
aliases: ["/docs/reference/obj/", "/docs/reference/table/", "/docs/reference/top-objects/", "/docs/reference/seq/"]
---

> 历史证据保留原始命令名、operation ID、PID 和计数；其中旧入口不是当前推荐用法。当前规范用法见第 2 节；JSON operation ID 保持兼容。没有重跑的分支不会因页面改名升级为通过。

## 1. 什么时候敲它（场景与边界）

从 `object` / `object summary` 查看当前数据库对象规模，再用 `object table [name]`、`object index [name]`、`object seq [name]` 钻取。可重复指定 `--schema app --schema public`；`--all-schemas` 包含所有 schema，二者不可同时使用。

默认盘点不逐对象取精确大小、不主动加对象锁。`--exact` 会对有界对象调用大小函数，可能等待锁，必须使用有限的 `--exact-budget`。表诊断提供六类线索，不替代根因分析，也不会自动 DROP INDEX。

## 2. 高频用法（直接复制）

```bash
kbdiag object
kbdiag object summary --schema app --schema public
kbdiag object summary --all-schemas
kbdiag object summary --schema app --exact --exact-budget 20
kbdiag object table orders
kbdiag object index orders_pkey
kbdiag object seq order_id_seq
```

可省略 `summary` 使用默认摘要入口。`--schema` 可重复；精确大小只处理预算允许的对象，检查输出中的 partial/skipped 信息。

## 3. 背后执行的 SQL 与生产影响

默认摘要/list 读取系统目录和统计视图，不对每个对象调用大小函数，避免为精确尺寸逐表取得锁。`--exact` 会调用关系大小函数并可能等待锁，因此应先评估窗口并限制预算。

`object table` 给出六类诊断线索：大小及 heap/index/TOAST、分区父/叶关系、vacuum/analyze 滞后与死元组比例、无效索引和零扫描（保护 PK/UNIQUE 并提示统计重置/备库影响）、HOT 更新比例、顺序扫描和 freeze/xmin 视界。它们是线索，不是确定根因；不会建议自动 DROP INDEX。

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

### 历史补充：table

采集于 2026-10-07（UTC+08），本地 KingbaseES V008R006C009B0014 主节点和备节点，数据库 `test`。工具是 Go 版源码提交 `96c874f` 编译的 `~/kbdiag`（linux/amd64 静态二进制）。这是测试环境实测，不代表生产环境验收。两个例子由注入脚本造出来：`public.kbdiag_inj_dead`（设了 `autovacuum_enabled=off`，插入 10000 行、删除 5000 行）和 `public.kbdiag_inj_tbl`（插入 20000 行、删除 5000 行，带主键和另一个索引）。数值只属于本次采样。

### 用法

```text
kbdiag table <name> [--json]
```

`<name>` 按 SQL 规则解析：用 `to_regclass`（参数绑定），不带引号的名字折成小写，按 `search_path` 找，和在 `ksql` 里写的一致。要大写就像 SQL 里那样加引号：`'"Name"'`。连接参数和 [`session`]({{< relref "/docs/reference/session" >}}) 相同，看的是当前连接的库（别的库用 `-d`）。

名字是空的是用法错误（退出码 64）。找不到是 UNKNOWN（3），不是用法错误，因为表可能在别的库里。

### 主库上的一张表

```bash
~/kbdiag object table orders
echo EXIT_CODE=$?
```

```text
table  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:20:57+08:00)

public.orders  (table)
  size        170 MB  (heap 62 MB, indexes 108 MB, no TOAST)
  rows        1000000 estimated; 1000000 live, 0 dead
  xid age     994  (autovacuum_freeze_max_age 200000000)
  mxid age    0
  reloptions  -

vacuum and analyze
  dead tuples             0, autovacuum threshold 200050
  last vacuum             9d 1h ago  (2 times)
  last autovacuum         never  (0 times)
  last analyze            9d 1h ago  (2 times)
  last autoanalyze        never  (0 times)
  modified since analyze  0

access since the statistics reset
  seq scans     21  (10000000 rows read)
  index scans   0  (0 rows fetched)
  rows written  0 inserted, 0 updated (0 HOT), 0 deleted
  heap blocks   23694 read, 108762 hit (82.1% hit)
  index blocks  6635 read, 10 hit (0.1% hit)

indexes: 3
  name                    size   scans  kind         definition
  idx_orders_user_status  30 MB  0      -            CREATE INDEX idx_orders_user_status ON public.orders USING btree (user_id, status)
  kbdiag_rev_idx          56 MB  0      -            CREATE INDEX kbdiag_rev_idx ON public.orders USING btree (md5((id)::text))
  orders_pkey             22 MB  0      primary key  CREATE UNIQUE INDEX orders_pkey ON public.orders USING btree (id)
EXIT_CODE=0
```

- `size` 是精确值，拆成堆、索引、TOAST，定义和 `object summary` 相同，所以同一张表两处数字一致。解析名字不加锁，大小是单独的 probe：有人拿 VACUUM FULL 之类锁着这张表时，只会丢掉大小（等到 `lock_timeout`），其余照常显示，文本会指向 `kbdiag lock`。
- `rows` 里估算值（`reltuples`）旁边是统计里的活元组和死元组。`xid age` 是冻结年龄，对照 `autovacuum_freeze_max_age`。
- `vacuum and analyze`：死元组对照 autovacuum 触发线，最近手工和自动的 vacuum、analyze 各多久前、几次，以及上次 analyze 之后的修改数。
- `access since the statistics reset`：扫描、读写的行数、块缓存命中，命中率保留一位小数，几次读盘不会被四舍五入成 100%。
- `indexes` 有大小、扫描次数、是不是主键和定义。
- 判定复用别的命令的规则，没有新规则：年龄对照和 `freeze` 同样的两条线（finding id 是 `freeze.table_age`），表级关了 autovacuum 又过线是 `vacuum.table_disabled`。这里两条都没触发，所以是 OK。

### 同一张表在备库上

```bash
~/kbdiag object table orders
echo EXIT_CODE=$?
```

```text
table  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-10-07T17:21:04+08:00)

public.orders  (table)
  size        170 MB  (heap 62 MB, indexes 108 MB, no TOAST)
  rows        1000000 estimated
  xid age     994  (autovacuum_freeze_max_age 200000000)
  mxid age    0
  reloptions  -

statistics: not_applicable  (standby: table statistics are local to each node and stay 0 here; run on the primary)

indexes: 3
  name                    size   scans  kind         definition
  idx_orders_user_status  30 MB  -      -            CREATE INDEX idx_orders_user_status ON public.orders USING btree (user_id, status)
  kbdiag_rev_idx          56 MB  -      -            CREATE INDEX kbdiag_rev_idx ON public.orders USING btree (md5((id)::text))
  orders_pkey             22 MB  -      primary key  CREATE UNIQUE INDEX orders_pkey ON public.orders USING btree (id)
EXIT_CODE=0
```

表统计是节点本地的，所以 `statistics` 是 `not_applicable`，索引扫描次数是 `-`（NULL，不是 0）。大小、行数估算和年龄是复制来的，照样显示，年龄照样判。

### 表级关了 autovacuum

```bash
~/kbdiag object table kbdiag_inj_dead
echo EXIT_CODE=$?
```

```text
table  WARN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:21:13+08:00)

[WARN] vacuum.table_disabled  table public.kbdiag_inj_dead has 5000 dead tuples, past its autovacuum threshold 2050, but autovacuum is off for it (autovacuum_enabled=off): nothing will clean it
  fix: VACUUM public.kbdiag_inj_dead  # connected to database test; turn autovacuum back on with ALTER TABLE ... RESET (autovacuum_enabled) unless it was turned off on purpose

public.kbdiag_inj_dead  (table)
  size        712 kB  (heap 704 kB, indexes 0 bytes, TOAST 8192 bytes)
  rows        10000 estimated; 5000 live, 5000 dead
  xid age     4  (autovacuum_freeze_max_age 200000000)
  mxid age    0
  reloptions  autovacuum_enabled=off

vacuum and analyze
  dead tuples             5000, autovacuum threshold 2050: due (autovacuum is off for this table)
  last vacuum             never  (0 times)
  last autovacuum         never  (0 times)
  last analyze            1s ago  (1 time)
  last autoanalyze        never  (0 times)
  modified since analyze  5000

access since the statistics reset
  seq scans     1  (10000 rows read)
  index scans   -
  rows written  10000 inserted, 0 updated (0 HOT), 5000 deleted
  heap blocks   87 read, 15335 hit (99.4% hit)
  index blocks  -

indexes: 0
EXIT_CODE=1
```

- finding 和 `kbdiag vacuum` 对这张表报的是同一条：`vacuum.table_disabled`，`fix` 也一样。`reloptions` 里能看到原因 `autovacuum_enabled=off`，文本写 `due (autovacuum is off for this table)`。
- `modified since analyze` 是 5000，和删掉的 5000 行对得上。

### 过了线但 autovacuum 开着

```bash
~/kbdiag object table kbdiag_inj_tbl
echo EXIT_CODE=$?
```

```text
table  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:21:18+08:00)

public.kbdiag_inj_tbl  (table)
  size        2504 kB  (heap 1520 kB, indexes 976 kB, TOAST 8192 bytes)
  rows        20000 estimated; 15000 live, 5000 dead
  xid age     5  (autovacuum_freeze_max_age 200000000)
  mxid age    0
  reloptions  -

vacuum and analyze
  dead tuples             5000, autovacuum threshold 4050: due
  last vacuum             never  (0 times)
  last autovacuum         never  (0 times)
  last analyze            1s ago  (1 time)
  last autoanalyze        never  (0 times)
  modified since analyze  5000

access since the statistics reset
  seq scans     3  (20000 rows read)
  index scans   0  (0 rows fetched)
  rows written  20000 inserted, 0 updated (0 HOT), 5000 deleted
  heap blocks   189 read, 25743 hit (99.2% hit)
  index blocks  122 read, 79374 hit (99.8% hit)

indexes: 2
  name                 size    scans  kind         definition
  kbdiag_inj_tbl_n     520 kB  0      -            CREATE INDEX kbdiag_inj_tbl_n ON public.kbdiag_inj_tbl USING btree (n)
  kbdiag_inj_tbl_pkey  456 kB  0      primary key  CREATE UNIQUE INDEX kbdiag_inj_tbl_pkey ON public.kbdiag_inj_tbl USING btree (id)
EXIT_CODE=0
```

5000 个死元组对着 4050 的触发线，所以写 `due`，但这张表 autovacuum 开着，下一轮 autovacuum 会处理它：没有 finding，结论 OK。

### 表不存在

```bash
~/kbdiag object table no_such_table
echo EXIT_CODE=$?
```

```text
kbdiag: no table "no_such_table" in database "test" (unquoted names fold to lower case; quote them as in SQL: '"Name"'; use -d for another database)
table  UNKNOWN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:21:19+08:00)

table: not found
EXIT_CODE=3
```

第一行是 stderr，说明不带引号的名字会折成小写，以及用 `-d` 选别的库。退出码 3（UNKNOWN），报告正文只有 `table: not found`。

### 退出码

| 退出码 | 含义 |
|---|---|
| 0 | OK |
| 1 | WARN：`freeze.table_age` 超过 `autovacuum_freeze_max_age`，或 `vacuum.table_disabled`（关了 autovacuum 又过了线） |
| 2 | FAIL：`freeze.table_age` 到了停止线（实验环境没造出来） |
| 3 | UNKNOWN：有数据没采到，或者表找不到 |
| 64 | 参数错误，包括名字为空 |
| 69 | 连不上数据库 |

[返回使用手册]({{< relref "/docs/reference" >}})

### 历史补充：top-objects

采集于 2026-10-07（UTC+08），本地 KingbaseES V008R006C009B0014 主节点和备节点，数据库 `test`。工具是 Go 版源码提交 `96c874f` 编译的 `~/kbdiag`（linux/amd64 静态二进制）。这是测试环境实测，不代表生产环境验收。没有注入故障。数值只属于本次采样。

### 用法

```text
kbdiag top-objects [--limit N] [--json]
```

| 参数 | 作用 |
|---|---|
| `--limit N` | 每个列表最多显示 N 行；默认 20，`0` 表示全部 |
| `--json` | 输出 JSON |

连接参数和 [`session`]({{< relref "/docs/reference/session" >}}) 相同，看的是当前连接的库。这条命令只展示，没有 finding。

### 主库

```bash
~/kbdiag object summary
echo EXIT_CODE=$?
```

```text
top-objects  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:20:57+08:00)

tables in test: 207, largest first  (total = heap + indexes + TOAST)
  table                       kind   total    heap     indexes  toast       rows (est.)
  public.orders               table  170 MB   62 MB    108 MB   -           1000000
  public.flight_psg_new_info  table  107 MB   64 MB    43 MB    -           1000000
  public.kbdiag_test          table  71 MB    43 MB    28 MB    8192 bytes  645750
  public.t_perf_test          table  8968 kB  6752 kB  2216 kB  -           100000
  pg_catalog._proc            table  4624 kB  1480 kB  712 kB   2432 kB     4650
  pg_catalog._dep             table  3816 kB  1160 kB  2656 kB  -           18518
  pg_catalog._att             table  3560 kB  2056 kB  1504 kB  -           11678
  pg_catalog._rewrite         table  2320 kB  664 kB   88 kB    1568 kB     576
  pg_catalog._desc            table  1616 kB  1296 kB  312 kB   8192 bytes  4923
  pg_catalog._stat            table  728 kB   520 kB   48 kB    160 kB      633
  pg_catalog._rel             table  640 kB   352 kB   288 kB   -           1244
  pg_catalog._typ             table  464 kB   272 kB   184 kB   8192 bytes  1304
  pg_catalog._op              table  328 kB   216 kB   112 kB   -           1062
  pg_catalog._amop            table  288 kB   112 kB   176 kB   -           1266
  pg_catalog._pkg             table  248 kB   64 kB    32 kB    152 kB      6
  pg_catalog._con             table  184 kB   80 kB    96 kB    8192 bytes  136
  pg_catalog._ind             table  176 kB   112 kB   64 kB    -           353
  pg_catalog._initprivs       table  168 kB   112 kB   48 kB    8192 bytes  777
  pg_catalog._amproc          table  160 kB   72 kB    88 kB    -           641
  pg_catalog._trigger         table  144 kB   64 kB    72 kB    8192 bytes  192
  ... 187 more not shown (--limit 0 shows all)

indexes in test: 271, largest first
  index                                     table                size
  public.kbdiag_rev_idx                     orders               56 MB
  public.idx_orders_user_status             orders               30 MB
  public.kbdiag_test_pkey                   kbdiag_test          28 MB
  public.flight_psg_new_info_pkey           flight_psg_new_info  22 MB
  public.idx_homs_flight_psg_new_info_tm    flight_psg_new_info  22 MB
  public.orders_pkey                        orders               22 MB
  public.t_perf_test_pkey                   t_perf_test          2216 kB
  pg_catalog._dep_depender_index            _dep                 1384 kB
  pg_catalog._dep_reference_index           _dep                 1224 kB
  pg_catalog._att_relid_attnam_index        _att                 888 kB
  pg_catalog._proc_proname_args_nsp_index   _proc                576 kB
  pg_catalog._att_relid_attnum_index        _att                 568 kB
  pg_catalog._desc_o_c_o_index              _desc                288 kB
  pg_catalog._proc_oid_index                _proc                136 kB
  pg_catalog._rel_relname_nsp_index         _rel                 104 kB
  pg_catalog._rel_tblspc_relfilenode_index  _rel                 88 kB
  pg_catalog._typ_typname_nsp_index         _typ                 88 kB
  pg_catalog._amop_fam_strat_index          _amop                72 kB
  pg_catalog._op_oprname_l_r_n_index        _op                  72 kB
  pg_catalog._rel_oid_index                 _rel                 72 kB
  ... 251 more not shown (--limit 0 shows all)
EXIT_CODE=0
```

- `tables` 按总大小排序。`total` 是堆、索引、TOAST 加起来：`total = heap + indexes + toast`。拆开是因为大是因为数据、索引还是大字段，处理办法不同。`heap` 是 `pg_table_size` 减去 TOAST，所以含 FSM 和 VM。TOAST 表和它的索引不单列，算在父表里。
- 大小是精确值，不是 `relpages` 估算（和 `freeze` 相反）：这条命令就是回答“现在谁占了空间”，批量导入后没 ANALYZE 的话 `relpages` 是旧的。代价是大小函数要加 `AccessShareLock`，所以表被 VACUUM FULL 这类操作锁住时，整条 probe 会在 `lock_timeout` 上 `skipped` 并写明原因，而不是给出部分结果。查询期间被删掉的表读成 NULL 并被过滤掉，所以 ETL 反复建删临时表不会让 probe 失败。
- `rows (est.)` 是 `reltuples`。
- `indexes` 列出最大的索引和它所属的表。这里只看大小，使用次数去看 `kbdiag object table <表名>`。
- 分区不会按父表汇总。
- 没有判定：多大算大没有客观线。所以都采到了才是 OK，有 probe 没采到就是 UNKNOWN。
- 实验环境里空间主要在测试用的表上（`orders`、`flight_psg_new_info`、`kbdiag_test`）。

### 备库和没有权限时

实验环境里，备库和 `kbdiag_ro` 账号（没有监控角色，走 `127.0.0.1`）返回的行和主库一致，只有第一行（角色、用户、时间）不同。大小不需要权限，所以什么都没被遮蔽。备库的采集在 kes-node2 上，`kbdiag_ro` 的在 kes-node1 上。

### 退出码

| 退出码 | 含义 |
|---|---|
| 0 | OK |
| 3 | UNKNOWN：有数据没采到或看不到 |
| 64 | 参数错误 |
| 69 | 连不上数据库 |

[返回使用手册]({{< relref "/docs/reference" >}})

### 历史补充：seq

采集于 2026-10-07（UTC+08），本地 KingbaseES V008R006C009B0014 主节点和备节点，数据库 `test`。工具是 Go 版源码提交 `96c874f` 编译的 `~/kbdiag`（linux/amd64 静态二进制）。这是测试环境实测，不代表生产环境验收。FAIL 的例子由注入脚本造出来：它建了 `public.kbdiag_inj_seq`（`maxvalue 3`），再用 `nextval` 把它用完。数值只属于本次采样。

### 用法

```text
kbdiag seq [--limit N] [--json]
```

| 参数 | 作用 |
|---|---|
| `--limit N` | 最多显示 N 个序列；默认 20，`0` 表示全部 |
| `--json` | 输出 JSON |

连接参数和 [`session`]({{< relref "/docs/reference/session" >}}) 相同，看的是当前连接的库。`--limit` 只裁列表，判定覆盖所有序列。

### 主库

```bash
~/kbdiag object seq
echo EXIT_CODE=$?
```

```text
seq  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:21:00+08:00)

sequences in test: 16, most used first
  sequence                                type     last     limit                used   left
  public.kbdiag_test_id_seq               integer  1311000  2147483647           0.06%  2.15e+09
  kdb_schedule.kdb_jobclass_jclid_seq     integer  5        2147483647           0.00%  2.15e+09
  perf.kwr_snapshots_snap_id_seq          integer  2        2147483647           0.00%  2.15e+09
  public.flight_psg_new_info_id_seq       bigint   1000000  9223372036854775807  0.00%  9.22e+18
  public.orders_id_seq                    bigint   1000000  9223372036854775807  0.00%  9.22e+18
  public.t_perf_test_id_seq               bigint   100000   9223372036854775807  0.00%  9.22e+18
  sysmac.sysmac_policy_oid_seq            bigint   1        9223372036854775807  0.00%  9.22e+18
  kdb_schedule.kdb_action_acid_seq        integer  -        2147483647           -      no value yet
  kdb_schedule.kdb_exception_jexid_seq    integer  -        2147483647           -      no value yet
  kdb_schedule.kdb_job_action_jaid_seq    integer  -        2147483647           -      no value yet
  kdb_schedule.kdb_joblog_jlgid_seq       integer  -        2147483647           -      no value yet
  kdb_schedule.kdb_jobsteplog_jslid_seq   integer  -        2147483647           -      no value yet
  kdb_schedule.kdb_schedule_job_sjid_seq  integer  -        2147483647           -      no value yet
  kdb_schedule.kdb_schedule_scid_seq      integer  -        2147483647           -      no value yet
  sys_catalog.global_chain_seq            bigint   -        9223372036854775807  -      no value yet
  sys_hm.hm_run_t_run_id_seq              integer  -        2147483647           -      no value yet
EXIT_CODE=0
```

- 序列按用掉的比例排序。`last` 是最后分配出去的值，`limit` 是它往哪边数到头（自己的 `MAXVALUE`，递减的序列是 `MINVALUE`），`used` 是用掉的比例，`left` 是还剩多少个值。计算是精确的（`math/big`）：bigint 序列跨满 int64，普通相减会溢出。
- 从没调用过、或者 `setval(..., false)` 之后的序列没有 last 值：显示成 `no value yet`，值是 `-`。
- 只判一件事：`seq.exhausted`（FAIL），即 `nextval` 已经报错。只是快用完的序列只展示，不报：多快算快没有客观线。会循环的序列不算用完，会写成 `cycles`（实验环境没采到）。

### 备库

```bash
~/kbdiag object seq
echo EXIT_CODE=$?
```

```text
seq  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-10-07T17:21:07+08:00)

sequences in test: 16, most used first
  on a standby a sequence reads up to 32 values ahead of the primary (and is not judged): run on the primary
  sequence                                type     last     limit                used   left
  public.kbdiag_test_id_seq               integer  1311029  2147483647           0.06%  2.15e+09
  kdb_schedule.kdb_jobclass_jclid_seq     integer  33       2147483647           0.00%  2.15e+09
  perf.kwr_snapshots_snap_id_seq          integer  33       2147483647           0.00%  2.15e+09
  public.flight_psg_new_info_id_seq       bigint   1000032  9223372036854775807  0.00%  9.22e+18
  public.orders_id_seq                    bigint   1000032  9223372036854775807  0.00%  9.22e+18
  public.t_perf_test_id_seq               bigint   100023   9223372036854775807  0.00%  9.22e+18
  sysmac.sysmac_policy_oid_seq            bigint   1        9223372036854775807  0.00%  9.22e+18
  kdb_schedule.kdb_action_acid_seq        integer  -        2147483647           -      no value yet
  kdb_schedule.kdb_exception_jexid_seq    integer  -        2147483647           -      no value yet
  kdb_schedule.kdb_job_action_jaid_seq    integer  -        2147483647           -      no value yet
  kdb_schedule.kdb_joblog_jlgid_seq       integer  -        2147483647           -      no value yet
  kdb_schedule.kdb_jobsteplog_jslid_seq   integer  -        2147483647           -      no value yet
  kdb_schedule.kdb_schedule_job_sjid_seq  integer  -        2147483647           -      no value yet
  kdb_schedule.kdb_schedule_scid_seq      integer  -        2147483647           -      no value yet
  sys_catalog.global_chain_seq            bigint   -        9223372036854775807  -      no value yet
  sys_hm.hm_run_t_run_id_seq              integer  -        2147483647           -      no value yet
EXIT_CODE=0
```

备库上的序列值是 WAL 里的副本，主库每次预写 32 个，所以备库可能读到“到头了”而主库还有值。文本说明了这点（`up to 32 values ahead of the primary`），备库不判：要到主库上跑 `seq`。上面的 `last` 确实比主库的大。

### 没有权限时

`kbdiag_ro`（没有监控角色，走 `127.0.0.1`）：

```bash
PGPASSWORD=... ~/kbdiag --host 127.0.0.1 -U kbdiag_ro seq
echo EXIT_CODE=$?
```

```text
seq  UNKNOWN  (KingbaseES V008R006C009B0014, primary, kbdiag_ro@remote, 2026-10-07T17:21:08+08:00)

sequences in test: 16, most used first
  sequence                                type     last  limit                used  left
  kdb_schedule.kdb_action_acid_seq        integer  ?     2147483647           ?     ?
  kdb_schedule.kdb_exception_jexid_seq    integer  ?     2147483647           ?     ?
  kdb_schedule.kdb_job_action_jaid_seq    integer  ?     2147483647           ?     ?
  kdb_schedule.kdb_jobclass_jclid_seq     integer  ?     2147483647           ?     ?
  kdb_schedule.kdb_joblog_jlgid_seq       integer  ?     2147483647           ?     ?
  kdb_schedule.kdb_jobsteplog_jslid_seq   integer  ?     2147483647           ?     ?
  kdb_schedule.kdb_schedule_job_sjid_seq  integer  ?     2147483647           ?     ?
  kdb_schedule.kdb_schedule_scid_seq      integer  ?     2147483647           ?     ?
  perf.kwr_snapshots_snap_id_seq          integer  ?     2147483647           ?     ?
  public.flight_psg_new_info_id_seq       bigint   ?     9223372036854775807  ?     ?
  public.kbdiag_test_id_seq               integer  ?     2147483647           ?     ?
  public.orders_id_seq                    bigint   ?     9223372036854775807  ?     ?
  public.t_perf_test_id_seq               bigint   ?     9223372036854775807  ?     ?
  sys_catalog.global_chain_seq            bigint   -     9223372036854775807  -     no value yet
  sys_hm.hm_run_t_run_id_seq              integer  -     2147483647           -     no value yet
  sysmac.sysmac_policy_oid_seq            bigint   ?     9223372036854775807  ?     ?
redacted: 14 rows of seq.list hide last_value (insufficient_privilege; grant SELECT on the sequences (sys_monitor does not cover them))
EXIT_CODE=3
```

- `?` 是这个账号读不了的 `last_value`（序列上没有 SELECT 权限），所以 `used` 和 `left` 算不出。SQL 按 oid 判权限，序列中途被删掉不会让整条 probe 失败。14 个看不到的行记在 `redacted` 里，提示给序列授予 `SELECT`：`sys_monitor` 不覆盖序列。
- 值是 `-` 的两行是从没调用过的序列（`no value yet`）：它和权限不够造成的 NULL 不是一回事，kbdiag 把两者分开。
- 结论是 UNKNOWN，因为没能看到这些值。

### 用完的序列

```bash
~/kbdiag object seq
echo EXIT_CODE=$?
```

```text
seq  FAIL  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:21:20+08:00)

[FAIL] seq.exhausted  sequence public.kbdiag_inj_seq (integer) is at 3, its limit is 3: nextval fails, so inserts that use it fail
  fix: ALTER SEQUENCE public.kbdiag_inj_seq MAXVALUE <higher>  # it stops at its MAXVALUE, short of what its type allows

sequences in test: 17, most used first
  sequence                                type     last     limit                used     left
  public.kbdiag_inj_seq                   integer  3        3                    100.00%  0
  public.kbdiag_test_id_seq               integer  1311000  2147483647           0.06%    2.15e+09
  kdb_schedule.kdb_jobclass_jclid_seq     integer  5        2147483647           0.00%    2.15e+09
  perf.kwr_snapshots_snap_id_seq          integer  2        2147483647           0.00%    2.15e+09
  public.flight_psg_new_info_id_seq       bigint   1000000  9223372036854775807  0.00%    9.22e+18
  public.orders_id_seq                    bigint   1000000  9223372036854775807  0.00%    9.22e+18
  public.t_perf_test_id_seq               bigint   100000   9223372036854775807  0.00%    9.22e+18
  sysmac.sysmac_policy_oid_seq            bigint   1        9223372036854775807  0.00%    9.22e+18
  kdb_schedule.kdb_action_acid_seq        integer  -        2147483647           -        no value yet
  kdb_schedule.kdb_exception_jexid_seq    integer  -        2147483647           -        no value yet
  kdb_schedule.kdb_job_action_jaid_seq    integer  -        2147483647           -        no value yet
  kdb_schedule.kdb_joblog_jlgid_seq       integer  -        2147483647           -        no value yet
  kdb_schedule.kdb_jobsteplog_jslid_seq   integer  -        2147483647           -        no value yet
  kdb_schedule.kdb_schedule_job_sjid_seq  integer  -        2147483647           -        no value yet
  kdb_schedule.kdb_schedule_scid_seq      integer  -        2147483647           -        no value yet
  sys_catalog.global_chain_seq            bigint   -        9223372036854775807  -        no value yet
  sys_hm.hm_run_t_run_id_seq              integer  -        2147483647           -        no value yet
EXIT_CODE=2
```

- `seq.exhausted` 是 FAIL：`nextval` 已经报错，用它的插入已经失败。线就是序列自己的上限，所以没有参数。
- `fix` 按是什么挡住了来给。这里序列停在自己的 `MAXVALUE` 3，比 `integer` 允许的小，所以建议把它调高。序列已经到了类型的边界时：int 或 smallint 改成 bigint（先改列，要重写表），bigint 只能换键。bigint 序列配 int 列、列先溢出的错配，这里不检测。

同一个库在备库上：

```bash
~/kbdiag object seq
echo EXIT_CODE=$?
```

```text
seq  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-10-07T17:21:21+08:00)

sequences in test: 17, most used first
  on a standby a sequence reads up to 32 values ahead of the primary (and is not judged): run on the primary
  sequence                                type     last     limit                used     left
  public.kbdiag_inj_seq                   integer  3        3                    100.00%  0
  public.kbdiag_test_id_seq               integer  1311029  2147483647           0.06%    2.15e+09
  kdb_schedule.kdb_jobclass_jclid_seq     integer  33       2147483647           0.00%    2.15e+09
  perf.kwr_snapshots_snap_id_seq          integer  33       2147483647           0.00%    2.15e+09
  public.flight_psg_new_info_id_seq       bigint   1000032  9223372036854775807  0.00%    9.22e+18
  public.orders_id_seq                    bigint   1000032  9223372036854775807  0.00%    9.22e+18
  public.t_perf_test_id_seq               bigint   100023   9223372036854775807  0.00%    9.22e+18
  sysmac.sysmac_policy_oid_seq            bigint   1        9223372036854775807  0.00%    9.22e+18
  kdb_schedule.kdb_action_acid_seq        integer  -        2147483647           -        no value yet
  kdb_schedule.kdb_exception_jexid_seq    integer  -        2147483647           -        no value yet
  kdb_schedule.kdb_job_action_jaid_seq    integer  -        2147483647           -        no value yet
  kdb_schedule.kdb_joblog_jlgid_seq       integer  -        2147483647           -        no value yet
  kdb_schedule.kdb_jobsteplog_jslid_seq   integer  -        2147483647           -        no value yet
  kdb_schedule.kdb_schedule_job_sjid_seq  integer  -        2147483647           -        no value yet
  kdb_schedule.kdb_schedule_scid_seq      integer  -        2147483647           -        no value yet
  sys_catalog.global_chain_seq            bigint   -        9223372036854775807  -        no value yet
  sys_hm.hm_run_t_run_id_seq              integer  -        2147483647           -        no value yet
EXIT_CODE=0
```

同样有 `100.00%` 这一行，备库仍然是 OK，因为它不判序列。

### 退出码

| 退出码 | 含义 |
|---|---|
| 0 | OK |
| 2 | FAIL：有序列取不出下一个值 |
| 3 | UNKNOWN：有数据没采到或看不到 |
| 64 | 参数错误 |
| 69 | 连不上数据库 |

[返回使用手册]({{< relref "/docs/reference" >}})

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 表尺寸或分区分布异常 | `object table <name>`，分别核对父表和叶子 |
| dead tuple 多或维护滞后 | 在主库核实统计、autovacuum 设置及维护窗口 |
| 索引无效/零扫描 | 核实约束用途、统计 reset 和主备角色；不要仅凭零扫描删除 |
| HOT 低或顺序扫描高 | 对照更新列、fillfactor、选择性和真实工作负载 |
| freeze age/xmin 可疑 | `kbdiag freeze` 与 `kbdiag txn`，追查旧事务/槽 |
