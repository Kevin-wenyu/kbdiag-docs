---
title: "freeze：诊断实战卡"
description: "同时展示全实例库龄和当前库/schema 的表龄，表级覆盖不能外推到所有数据库。"
weight: 110
---

> 历史证据保留原始命令名、operation ID、PID 和计数；其中旧入口不是当前推荐用法。当前规范用法见第 2 节；JSON operation ID 保持兼容。没有重跑的分支不会因页面改名升级为通过。

## 1. 什么时候敲它（场景与边界）

同时展示全实例库龄和当前库/schema 的表龄，表级覆盖不能外推到所有数据库。

## 2. 高频用法（直接复制）

```bash
kbdiag freeze
kbdiag freeze --schema app
kbdiag -d otherdb freeze
```

## 3. 背后执行的 SQL 与生产影响

读取系统目录、xid 能力与冻结阈值，schema 过滤只影响表。按探测的 4/8 字节 xid 选择逻辑，不能将 V8 的 32 位 stop limit 套到 V9 的 64 位 xid；不执行 FREEZE。

## 4. 输出怎么看与双版本验证矩阵

vacuum 触发线基于 threshold、scale factor 和估算行数，表选项可覆盖默认值；过线且 autovacuum 开启只是 due，不代表它已失效。freeze 将数据库 age 与服务器停止/冻结阈值对照；遇到高龄还需查旧事务、prepared 事务和复制槽 xmin。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S4 限定 schema 的 freeze OK/0；schema 仅影响表；保留 xid 宽度验证，未注入高位 xid/真实回卷。 V8: 4-byte xid. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 保留此前 freeze smoke，未模拟回卷或改动高位 xid 计数器。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S4 限定 schema 的 freeze OK/0；schema 仅影响表；保留 xid 宽度验证，未注入高位 xid/真实回卷。 V9: 8-byte xid; 32-bit PG12 stop limit not applicable. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 保留此前 freeze smoke，未模拟回卷或改动高位 xid 计数器。 |


### 4.1 实采证据

以下为 2026-11-29 实验室原始脱敏摘录，代码基线 `ca116f2`（含 `a5ecce8` 与 `8ffcefb`）。只列本域的采集，不把其他命令或主库注入算作当前节点通过；未提供的分支保留 not_run / L1/L2_only。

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

### 历史补充：freeze

采集于 2026-10-07（UTC+08），本地 KingbaseES V008R006C009B0014 主节点和备节点，数据库 `test`。工具是 Go 版源码提交 `96c874f` 编译的 `~/kbdiag`（linux/amd64 静态二进制）。这是测试环境实测，不代表生产环境验收。两个节点都是正常状态，没有注入故障，所以例子全是 OK。WARN 和 FAIL 在实验环境里没有造出来（见最后一节）。数值只属于本次采样。

### 用法

```text
kbdiag freeze [--limit N] [--json]
```

| 参数 | 作用 |
|---|---|
| `--limit N` | 最多显示 N 张表；默认 20，`0` 表示全部 |
| `--json` | 输出 JSON |

连接参数和 [`session`]({{< relref "/docs/reference/session" >}}) 相同。`--limit` 只裁表的列表，判定始终覆盖所有库和所有表。

### 主库，正常

```bash
~/kbdiag freeze
echo EXIT_CODE=$?
```

```text
freeze  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:20:54+08:00)

limits
  autovacuum_freeze_max_age            200000000
  autovacuum_multixact_freeze_max_age  400000000
  xid stop limit                       2146483647  (new transaction IDs are refused)

databases: 7
  name       xid age  of freeze max  mxid age  xids left
  esrep      5672     0%             0         2146477975
  kingbase   5672     0%             0         2146477975
  mydb       5672     0%             0         2146477975
  security   5672     0%             0         2146477975
  template0  5672     0%             0         2146477975
  template1  5672     0%             0         2146477975
  test       5672     0%             0         2146477975

tables in test: 288, oldest first
  relation                                    kind   xid age  mxid age  heap (est.)
  information_schema.sql_features             table  5672     0         56 kB
  information_schema.sql_implementation_info  table  5672     0         8192 bytes
  information_schema.sql_languages            table  5672     0         8192 bytes
  information_schema.sql_packages             table  5672     0         8192 bytes
  information_schema.sql_parts                table  5672     0         8192 bytes
  information_schema.sql_sizing               table  5672     0         8192 bytes
  information_schema.sql_sizing_profiles      table  5672     0         0 bytes
  pg_catalog._agg                             table  5672     0         24 kB
  pg_catalog._am                              table  5672     0         8192 bytes
  pg_catalog._amop                            table  5672     0         80 kB
  pg_catalog._amproc                          table  5672     0         40 kB
  pg_catalog._anonpolicy                      table  5672     0         0 bytes
  pg_catalog._att                             table  5672     0         2024 kB
  pg_catalog._attdef                          table  5672     0         24 kB
  pg_catalog._audit_blocklog                  table  5672     0         0 bytes
  pg_catalog._audit_userlog                   table  5672     0         0 bytes
  pg_catalog._authid                          table  5672     0         8192 bytes
  pg_catalog._authmem                         table  5672     0         8192 bytes
  pg_catalog._cast                            table  5672     0         24 kB
  pg_catalog._ce_col                          table  5672     0         0 bytes
  ... 268 more not shown (--limit 0 shows all)
EXIT_CODE=0
```

- `limits` 是 kbdiag 用来比较的两条线，都来自服务器：`autovacuum_freeze_max_age`（WARN 线：到这里 autovacuum 就必须强制冻结）和停止线（FAIL 线：服务器拒绝分配新的事务号，写事务会失败）。停止线是 PG12 内核的常数，xid 是回卷点（2^31 - 1）之前 100 万，multixact 是 100。kbdiag 没有自己编阈值。
- `databases` 一库一行：`xid age`、`mxid age` 是这个库最老的未冻结 xid 和 multixact 的年龄，`of freeze max` 是 xid 年龄占 `autovacuum_freeze_max_age` 的百分比，`xids left` 是离停止线还能再分配多少个事务号。
- 判定按库做。库的年龄就是它最老的表，逐表出 finding 会把同一个问题报几十遍。`tables` 只列当前连接的库，最老的在前；要看别的库用 `kbdiag -d <库名> freeze`。
- `heap (est.)` 是 `relpages x block_size` 的估算。精确的大小函数要给每张表加锁，而救回卷时常有 VACUUM FULL、TRUNCATE，整条 probe 会卡到 `lock_timeout` 失败。
- `relfrozenxid` 为 0 的表（比如 `_kingbase_loginfo`）不列：`age(0)` 会读成 2147483647，会误报 FAIL。
- 备库上的年龄是复制过来的，和主库一样（kes-node2 上的实采输出，每个库都是 5672）。要修的话，VACUUM 仍然要到主库上跑。

二进制自己打印的参数说明：

```bash
~/kbdiag freeze --help
echo EXIT_CODE=$?
```

```text
How far each database is from transaction ID wraparound; the oldest tables of this one

Usage:
  kbdiag freeze [flags]

Flags:
  -h, --help        help for freeze
      --limit int   max rows to show, 0 for all (findings still cover every row) (default 20)

Global Flags:
  -d, --dbname string      database to connect to (default "test")
      --host string        server host, or socket directory (default /tmp)
      --json               print the report as JSON
  -p, --port int           server port (default 54321)
      --timeout duration   statement timeout for each query (default 10s)
  -U, --user string        database user (password from PGPASSWORD or ~/.pgpass) (default "system")
EXIT_CODE=0
```

### WARN 和 FAIL：实验环境没有造出来

两种 finding 都没有造出来，因为要把事务计数推到几亿个 xid。下面按源码写，不是实采；id 都是 `freeze.database_age`（`kbdiag object table` 里是 `freeze.table_age`）：

- WARN：某个库的 xid 年龄达到 `autovacuum_freeze_max_age`，或 multixact 年龄达到 `autovacuum_multixact_freeze_max_age`。防回卷的 autovacuum 该跑了，或者跑不完。
- FAIL：xid 年龄离回卷点不到 100 万（multixact 不到 100）。服务器拒绝分配新的事务号，写操作失败。
- 下一步指向 `kbdiag txn`、`kbdiag slots`（谁压着视界）、别的库用 `kbdiag -d <库名> freeze`，以及在主库上跑的 `VACUUM (FREEZE)`。
- 读不到参数时，FAIL 仍然能判（停止线是常数）；年龄在停止线以下就是 UNKNOWN。

### 退出码

| 退出码 | 含义 |
|---|---|
| 0 | OK |
| 1 | WARN：超过 `autovacuum_freeze_max_age`（实验环境没造出来） |
| 2 | FAIL：到了停止线（实验环境没造出来） |
| 3 | UNKNOWN：有数据没采到或看不到 |
| 64 | 参数错误 |
| 69 | 连不上数据库 |

[返回使用手册]({{< relref "/docs/reference" >}})

## 5. 看到异常下一步做什么

检查 kbdiag txn 和 kbdiag slots；其他库用 -d <database> 重连，在主库评估维护。
