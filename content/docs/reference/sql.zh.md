---
title: "sql：累计统计与单条画像"
description: "按累计资源消耗筛选 SQL，并按有符号 queryid 查询画像。"
weight: 70
aliases: ["/docs/reference/top/"]
---

> 历史证据保留原始命令名、operation ID、PID 和计数；其中旧入口不是当前推荐用法。当前规范用法见第 2 节；JSON operation ID 保持兼容。没有重跑的分支不会因页面改名升级为通过。

## 1. 什么时候敲它（场景与边界）

用 `kbdiag sql top` 找累计调用、耗时、I/O 或临时块突出的语句，再用 `kbdiag sql show --id=<int64>` 查看某个 queryid 的累计画像。queryid 是有符号 64 位整数，可能为负数。

统计按 `(dbid, userid, queryid)` 保留身份。相同 queryid 在不同数据库/用户下会分别显示，不会盲目合并。统计累计到统计重置，重置时间可能未知；不代表当前瞬时负载。

## 2. 高频用法（直接复制）

```bash
kbdiag sql top --by=time
kbdiag sql top --by=calls --sql-db=appdb --sql-user=reader --limit=20
kbdiag sql top --by=io
kbdiag sql show --id=-1234567890123456789
kbdiag sql show --id=123 --sql-db=appdb --sql-user=reader
```

`--by` 可按 time、mean、calls、io、temp 排序；`--sql-db` 与 `--sql-user` 是统计数据过滤器，与连接参数 `-d`、`-U` 不同。`show` 可用同样过滤器区分同 queryid 的身份。

## 3. 背后执行的 SQL 与生产影响

读取当前数据库安装的 `sys_stat_statements` 视图及必要的活动会话视图；不扫描业务表、不执行语句，也**绝不自动在线 EXPLAIN**。`--debug` 可查看查询模板、变体、行数与耗时。

只有能力探测确认 `sys_stat_activity.queryid` 存在时才按 queryid 关联活动会话。V9 可在该能力存在时关联；V8 没有该列时明确显示 `unavailable`，不会用 SQL 文本相等来假装关联。查看执行计划需在获批环境由 DBA 手工执行。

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

### 历史补充：统计关闭


采集于 2026-10-07（UTC+08），本地 KingbaseES V008R006C009B0014 主节点和备节点，数据库 `test`。工具是 Go 版源码提交 `96c874f` 编译的 `~/kbdiag`（linux/amd64 静态二进制）。这是测试环境实测，不代表生产环境验收。没有注入故障。实验环境两个节点上 `sys_stat_statements.track` 都是 `none`，没有在收集语句，`top` 没有行可显示。这一页展示的就是这种情况，也是实验环境的真实状态。统计开着的情况没有采到（见最后一节）。

### 用法

```text
kbdiag top [--limit N] [--by time|mean|calls|io|temp] [--json]
```

| 参数 | 作用 |
|---|---|
| `--limit N` | 最多显示 N 条语句；默认 20，`0` 表示全部 |
| `--by ORDER` | 排序方式：`time`（累计执行时间，默认）、`mean`（每次耗时）、`calls`（调用次数）、`io`（读盘块数）、`temp`（写临时文件块数）。它是排序，不是过滤 |
| `--json` | 输出 JSON |

`--by` 给了别的值是用法错误（退出码 64）。连接参数和 [`sessions`]({{< relref "/docs/reference/session" >}}) 相同。

### 没在收集语句

```bash
~/kbdiag sql top
echo EXIT_CODE=$?
```

```text
top  UNKNOWN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:20:58+08:00)

statements: skipped  (sys_stat_statements.track=none: statements are not being collected; set it to top or all)
EXIT_CODE=3
```

- `skipped` 并写明原因，结论是 UNKNOWN：空表加 OK 等于说“没有昂贵的 SQL”，而实际上什么都没测。备库（kes-node2）上打印的一样。
- 打开它的开关是 `sys_stat_statements.track`（`top` 或 `all`）。另外两种原因有各自的提示：库没加载进 `shared_preload_libraries`（要重启），或者扩展没装在当前库（`CREATE EXTENSION sys_stat_statements`，或者用 `-d`）。
- 视图按 `sys_extension` 找到的 schema 读，不走 `search_path`：否则别人在 `public` 里放一个同名视图，就能让 kbdiag 报假数据。
- 本连接的 `track=none` 不等于没有数据（角色、库可以自己设，`save=on` 也会留着旧数据），所以 kbdiag 照样读视图，一行都没有才写 `skipped`。

### 统计开着时：没有采到

按源码写，不是实采：语句被收集时，输出是一张表，列是 `total`、`share`、`calls`、`mean`、`rows`、`read`、`temp`、`user`、`database`、`query`，表头说明数值是自上次重置以来的累计值。

- `share` 是这条语句占全部执行时间的比例，直接回答“数据库的时间花在哪”。哪条 SQL 算太贵没有客观线，所以 `top` 只展示，没有 finding。
- 数值是自上次统计重置以来的累计值。这个版本没有 `sys_stat_statements_info`，重置时间拿不到，表头直说了这点。`read` 和 `temp` 的单位是块。
- `track=all` 时，函数里执行的语句会在调用它的语句里再算一次，所以比例加起来会超过 100%，文本会说明。`track=none` 但有行时，文本说明这些是之前收集的，或者来自自己设了 `track` 的角色和库。
- 时间按量级换单位（0.09 ms、503 ms、1.75 s）。这个账号看不到的 query 显示 `?`。
- `top --interval`（最近 N 秒）这个版本不做。

### 退出码

| 退出码 | 含义 |
|---|---|
| 0 | OK：语句有被收集 |
| 3 | UNKNOWN：有数据没采到或看不到 |
| 64 | 参数错误，包括 `--by` 的值不对 |
| 69 | 连不上数据库 |

[返回使用手册]({{< relref "/docs/reference" >}})

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 累计耗时/调用突出 | 用 `sql show --id=<queryid>` 核对身份、计数和窗口 |
| 出现多个相同 queryid | 分别核对 dbid/userid，按库或用户过滤 |
| 当前有匹配活动会话 | 用 `kbdiag session <pid>` 检查等待和状态 |
| 需要执行计划 | 在获批环境由 DBA 手工 EXPLAIN；kbdiag 不自动执行 |
