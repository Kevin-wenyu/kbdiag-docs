---
title: "object: object inventory and diagnostics"
description: "Survey objects by schema and drill into tables, indexes and sequences."
weight: 90
aliases: ["/docs/reference/obj/", "/docs/reference/table/", "/docs/reference/top-objects/", "/docs/reference/seq/"]
---

> Historical evidence retains original command names, operation IDs, PIDs and counters. Old routes inside captures are not current recipes; use section 2. JSON operation IDs remain compatible. Renaming a page does not upgrade untested branches to passed.

## 1. When to run (scope & boundaries)

Use `object` / `object summary` to survey the current database, then drill into `object table [name]`, `object index [name]` or `object seq [name]`. Repeat `--schema app --schema public` to select schemas; `--all-schemas` includes every schema and cannot be combined with `--schema`.

Default inventory does not request exact size for each object or proactively lock objects. `--exact` calls size functions for a bounded set and may wait for locks, so always set a finite `--exact-budget`. Table diagnostics offer six clues, not root-cause certainty, and never call for automatic DROP INDEX.

## 2. Common recipes

```bash
kbdiag object
kbdiag object summary --schema app --schema public
kbdiag object summary --all-schemas
kbdiag object summary --schema app --exact --exact-budget 20
kbdiag object table orders
kbdiag object index orders_pkey
kbdiag object seq order_id_seq
```

The default `object` entry is the summary view. `--schema` is repeatable; exact sizes are bounded by the budget. Check partial/skipped counts in the output.

## 3. SQL executed & production impact

Default summaries and lists read catalogs and statistics without calling size functions for every object, avoiding relation locks for exact sizing. `--exact` calls relation-size functions and may wait for locks; assess the maintenance window and cap the budget.

`object table` presents six diagnostic clues: size and heap/index/TOAST breakdown with partition parent/leaf context; vacuum/analyze lag and dead-tuple ratio; invalid and zero-scan indexes with PK/UNIQUE safeguards and reset/standby caveats; HOT update ratio; sequential scans; and freeze age/xmin horizon. These are clues, not certain causes, and do not recommend automatic DROP INDEX.

## 4. Reading the output & dual-version validation matrix

Start with the summary to narrow schemas and objects. A partition parent has no leaf storage of its own; inspect leaves separately to avoid double counting. `idx_scan=0` depends on reset window and standby-local statistics, and PK/UNIQUE indexes also enforce constraints. HOT ratio is defined only when updates occurred.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S3: multi-schema scope, partition parent/leaves, bounded exact sizing, six table clues, unused/invalid indexes and exhausted sequence verified. Inventory 0; exhausted sequence FAIL/2; cleanup 0. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Prior catalog/scoped-object smoke retained; no standby object fault injection. Node-local index usage is not a primary-workload verdict. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S3: multi-schema scope, partition parent/leaves, bounded exact sizing, six table clues, unused/invalid indexes and exhausted sequence verified. Inventory 0; exhausted sequence FAIL/2; cleanup 0. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Prior catalog/scoped-object smoke retained; no standby object fault injection. Node-local index usage is not a primary-workload verdict. |


### 4.1 Real output examples and evidence scope

Sources are clean captures under local `/tmp/kbdiag-live-examples/v8/` and `v9/`, cross-checked with JSON and exit codes. Integrated code baseline: `ca116f2` (contains `a5ecce8` and `8ffcefb`). Excerpts select relevant sections; values are not invented and untested fault branches are not marked passed.

**V8 live excerpt** — `v8/s3-partitioned.txt`, code `a5ecce8`.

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

**V9 live excerpt** — `v9/s3-partitioned.txt`, code `8ffcefb`.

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

**V9 live excerpt** — `v9/s3-table.txt`, code `8ffcefb`.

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

**V8 live excerpt** — `v8/s3-invalid.txt`, code `a5ecce8`.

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

**V9 live excerpt** — `v9/s3-seq.txt`, code `8ffcefb`.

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

Parent self estimates are zero; parent subtree is the sum of leaf estimates (V8 240 KiB, V9 32 KiB). Do not add parent subtree and leaves again. Exact table storage includes different auxiliary storage and must not be mixed with heap page estimates. Invalid-index inventory can exit 0 while explicitly showing invalid rows; only the exhausted sequence here exits 2.

### Historical supplement: table

Captured on 2026-10-07 (UTC+08) on a local KingbaseES V008R006C009B0014 primary and standby, database `test`, using `~/kbdiag` built from Go source commit `96c874f` (static linux/amd64 binary). This is lab evidence, not production validation. Two WARN/OK examples were created by injection scripts: `public.kbdiag_inj_dead` (table with `autovacuum_enabled=off`, 10000 rows inserted and 5000 deleted) and `public.kbdiag_inj_tbl` (20000 rows inserted, 5000 deleted, with a primary key and a second index). Values belong to this capture only.

### Usage

```text
kbdiag table <name> [--json]
```

`<name>` follows SQL rules: it is resolved with `to_regclass` (as a bound parameter), so an unquoted name folds to lower case and is found through the `search_path`, the same as in `ksql`. Quote it as in SQL for upper case: `'"Name"'`. Connection options are the same as for [`session`]({{< relref "/docs/reference/session" >}}) and it looks at the database you are connected to (use `-d` for another).

An empty name is a usage error (exit code 64). A name that cannot be found is UNKNOWN (3), not a usage error, because the table may live in another database.

### A table on the primary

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

- `size` is exact and split into heap, indexes and TOAST. It uses the same definition as `object summary`, so the same table shows the same numbers on both. Resolving the name takes no lock, and the size is its own probe: if someone holds the table with VACUUM FULL, only the size is lost (after `lock_timeout`), the rest still shows, and the text points you to `kbdiag lock`.
- `rows` has the estimate (`reltuples`) beside the live and dead tuples from the statistics. `xid age` is the freeze age against `autovacuum_freeze_max_age`.
- `vacuum and analyze`: dead tuples against the autovacuum trigger line, the last manual and automatic vacuum and analyze with their counts, and the changes since the last analyze.
- `access since the statistics reset`: scans, rows read and written, and block cache hits, one decimal place so that a few disk reads are not rounded to 100%.
- `indexes` has size, scan count, whether it is the primary key, and the definition.
- The judgment is the same as in the other commands, not a new rule: the age against the same two lines as `freeze` (finding id `freeze.table_age`), and a table with autovacuum off that is past its line as `vacuum.table_disabled`. Neither fires here, so it is OK.

### The same table on the standby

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

Table statistics are local to each node, so `statistics` is `not_applicable` and the index scan counts are `-` (NULL, not 0). The size, row estimate and age are replicated and still shown, and the age is still judged.

### A table with autovacuum off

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

- The finding is the same one `kbdiag vacuum` raises for this table: `vacuum.table_disabled`, with the same `fix`. `reloptions` shows the cause, `autovacuum_enabled=off`, and the text says `due (autovacuum is off for this table)`.
- `modified since analyze` is 5000, matching the 5000 deleted rows.

### A table past its line with autovacuum on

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

5000 dead tuples against a threshold of 4050, so it says `due`, but autovacuum is on for this table, so the next autovacuum round will take it: no finding, verdict OK.

### A table that does not exist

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

The first line is stderr. It says that unquoted names fold to lower case and that `-d` selects another database. Exit code 3 (UNKNOWN), and the report body only has `table: not found`.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | OK |
| 1 | WARN: `freeze.table_age` past `autovacuum_freeze_max_age`, or `vacuum.table_disabled` (autovacuum off and past its line) |
| 2 | FAIL: `freeze.table_age` at the stop limit (not produced in the lab) |
| 3 | UNKNOWN: data not collected, or the table was not found |
| 64 | Usage error, including an empty name |
| 69 | Cannot connect |

[Back to the manual]({{< relref "/docs/reference" >}})

### Historical supplement: top-objects

Captured on 2026-10-07 (UTC+08) on a local KingbaseES V008R006C009B0014 primary and standby, database `test`, using `~/kbdiag` built from Go source commit `96c874f` (static linux/amd64 binary). This is lab evidence, not production validation. Nothing was injected. Values belong to this capture only.

### Usage

```text
kbdiag top-objects [--limit N] [--json]
```

| Option | Effect |
|---|---|
| `--limit N` | Show at most N rows per list; default 20, `0` for all |
| `--json` | Print JSON |

Connection options are the same as for [`session`]({{< relref "/docs/reference/session" >}}) and it looks at the database you are connected to. This command only shows; it has no findings.

### Primary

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

- `tables` ordered by total size. `total` is the heap, indexes and TOAST added together: `total = heap + indexes + toast`. The split answers "is it big because of data, indexes or large columns", and the remedies differ. `heap` is `pg_table_size` minus TOAST, so it includes the free space and visibility maps. A TOAST table and its index are not listed on their own; they count under the parent table.
- Sizes are exact, not `relpages` estimates (the opposite of `freeze`): this command's whole point is "who takes space now", and after a bulk load without ANALYZE `relpages` is stale. The cost is that the size functions take an `AccessShareLock`, so when a table is held by something like VACUUM FULL the whole probe is `skipped` at `lock_timeout` with the reason written out, instead of showing partial results. A table dropped while the query runs reads NULL and is filtered out, so an ETL that creates and drops temporary tables does not fail the probe.
- `rows (est.)` is `reltuples`.
- `indexes` lists the largest indexes with the table they belong to. Size is the whole point, so the usage count is on `kbdiag object table <name>`.
- Partitions are not summed up to their parent.
- No judgment: how big is too big has no objective line. So the verdict is OK only when everything was collected; an uncollected probe makes it UNKNOWN.
- The lab shows the bulk of the space in tables created for tests (`orders`, `flight_psg_new_info`, `kbdiag_test`).

### Standby and without privileges

The standby and a `kbdiag_ro` account (no monitoring role, over `127.0.0.1`) return the same rows as the primary in the lab; only the first line differs (role, user, time). Sizes need no privilege, so nothing is hidden. The standby capture is from kes-node2, the `kbdiag_ro` one from kes-node1.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | OK |
| 3 | UNKNOWN: data not collected or not visible |
| 64 | Usage error |
| 69 | Cannot connect |

[Back to the manual]({{< relref "/docs/reference" >}})

### Historical supplement: seq

Captured on 2026-10-07 (UTC+08) on a local KingbaseES V008R006C009B0014 primary and standby, database `test`, using `~/kbdiag` built from Go source commit `96c874f` (static linux/amd64 binary). This is lab evidence, not production validation. The FAIL example was created by an injection script: it created `public.kbdiag_inj_seq` with `maxvalue 3` and used it up with `nextval`. Values belong to this capture only.

### Usage

```text
kbdiag seq [--limit N] [--json]
```

| Option | Effect |
|---|---|
| `--limit N` | Show at most N sequences; default 20, `0` for all |
| `--json` | Print JSON |

Connection options are the same as for [`session`]({{< relref "/docs/reference/session" >}}) and it looks at the database you are connected to. `--limit` only trims the list; the finding covers every sequence.

### Primary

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

- The sequences are ordered by how much of their range is used. `last` is the last value handed out, `limit` the end of the range it counts toward (its own `MAXVALUE`, or `MINVALUE` for a descending one), `used` the share, `left` how many values remain. The arithmetic is exact (`math/big`), since a bigint sequence spans the whole int64 range and plain subtraction would overflow.
- A sequence that has never been called, or was reset with `setval(..., false)`, has no last value: it is shown as `no value yet`, with `-`.
- Only one thing is judged: `seq.exhausted` (FAIL), when `nextval` already fails. A sequence that merely runs low is shown, not reported: how low is too low has no objective line. A sequence that cycles does not count as used up; it would be written as `cycles` (not captured in the lab).

### Standby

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

A standby's sequence value is the copy in the WAL, and the primary writes 32 values ahead each time, so a standby can read "at the end" while the primary still has values. The text says so (`up to 32 values ahead of the primary`), and the standby is not judged: run `seq` on the primary. The `last` values above are indeed larger than the primary's.

### Without privileges

`kbdiag_ro` (no monitoring role, over `127.0.0.1`):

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

- `?` is a `last_value` this account may not read (no SELECT on the sequence), so `used` and `left` cannot be computed. The SQL checks the privilege by oid, so a sequence dropped meanwhile does not fail the whole probe. The 14 hidden rows are in `redacted`, with the advice to grant `SELECT` on the sequences: `sys_monitor` does not cover them.
- The two rows with `-` are sequences never called (`no value yet`): that is not the same NULL as a privilege gap, and kbdiag keeps the two apart.
- The verdict is UNKNOWN, because it could not see the values.

### An exhausted sequence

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

- `seq.exhausted` is a FAIL: `nextval` fails, so inserts that use it already fail. The line is the sequence's own limit, so there is no option for it.
- The `fix` depends on what blocks it. Here the sequence stops at its own `MAXVALUE` 3, short of what `integer` allows, so it raises that. When the sequence is at the limit of its type, an int or smallint becomes bigint (change the column first; this rewrites the table), and a bigint has no remedy but a new key. A sequence with a mismatched bigint sequence on an int column, where the column overflows first, is not detected.

The same database on the standby:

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

Same `100.00%` row, and the standby still says OK because it does not judge sequences.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | OK |
| 2 | FAIL: a sequence cannot hand out another value |
| 3 | UNKNOWN: data not collected or not visible |
| 64 | Usage error |
| 69 | Cannot connect |

[Back to the manual]({{< relref "/docs/reference" >}})

## 5. What to do next

| Signal | Next step |
|---|---|
| Table size or partition distribution looks unusual | `object table <name>`; inspect parent and leaves separately |
| Many dead tuples or stale maintenance | Verify statistics, autovacuum settings and maintenance window on the primary |
| Invalid or zero-scan index | Check constraint role, reset window and node role; do not drop based only on zero scans |
| Low HOT or many sequential scans | Compare updated columns, fillfactor, selectivity and real workload |
| Freeze age/xmin looks concerning | Use `kbdiag freeze` and `kbdiag txn` to investigate old transactions/slots |
