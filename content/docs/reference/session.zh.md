---
title: "session：会话总览与 PID 钻取"
description: "先看活动会话，再查看单个 PID 的 SQL、等待、锁与执行进度。"
weight: 30
aliases: ["/docs/reference/sessions/", "/docs/reference/waits/"]
---

> 历史证据保留原始命令名、operation ID、PID 和计数；其中旧入口不是当前推荐用法。当前规范用法见第 2 节；JSON operation ID 保持兼容。没有重跑的分支不会因页面改名升级为通过。

## 1. 什么时候敲它（场景与边界）

从 `session` 或 `lock` 找到可疑 PID 后，用 `session <pid>` 查看该会话快照：身份、当前/最后 SQL、等待、持有/等待的锁，以及适用时的执行进度。它只观察当前状态，不会取消会话或执行 SQL。

等待分布用 `kbdiag session waits`；正在运行的操作阶段用 `kbdiag progress`；锁树用 `kbdiag lock --tree`；xmin 视界用 `kbdiag txn`。快照会变化，PID 也可能在再次采集前结束。

## 2. 高频用法（直接复制）

```bash
kbdiag session
kbdiag session --wide
kbdiag session 12345
kbdiag session 12345 --json
kbdiag session waits
kbdiag progress
```

`session` 不带 PID 时显示总览（隐藏兼容别名 `sessions`），`session <pid>` 钻取单个后端；`session waits` 和 `progress` 为实例级视图。使用全局连接参数（如 `--host`、`-p`、`-U`、`-d`）连接目标实例。

## 3. 背后执行的 SQL 与生产影响

命令读取会话活动、锁与可用的进度视图，不扫描业务表、不执行会话 SQL。诊断连接为只读并受命令预算约束；权限不足时敏感列会遮蔽，不能把 `?` 当作空值。`--debug` 可查看 SQL 模板和采集元数据。

等待和 progress 是不同视图，进度仅在对应操作正在运行且服务端提供相关行时出现。命令不会因看到慢 SQL 而自动运行 `EXPLAIN`。

## 4. 输出怎么看与双版本验证矩阵

先核对 PID、用户/数据库、状态和语句，再看等待事件、锁及 progress 阶段。`idle in transaction` 表示事务仍开着但会话当前空闲；是否阻塞别人要看锁信息，是否压住 xmin 要继续查 `txn`。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S1：持锁者/DDL 详情与 waits 实测；锁 finding 为 WARN/1，短时会话总览仍可 OK/0；S2 holder、S9 负载采集通过。V8 缺少 activity queryid，实时关联明确 unavailable。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 保留此前 session/waits/progress smoke；未在备库注入阻塞链；S2 的角色差异由 txn 实测。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S1：持锁者/DDL 详情与 waits 实测；锁 finding 为 WARN/1，短时会话总览仍可 OK/0；S2 holder、S9 负载采集通过。V9 负 queryid 与实时 PID 关联已验证。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 保留此前 session/waits/progress smoke；未在备库注入阻塞链；S2 的角色差异由 txn 实测。 |


### 4.1 真实输出示例与证据范围

来源为本机 `/tmp/kbdiag-live-examples/v8/` 与 `v9/` 的干净捕获；已核对 text/JSON/退出码。代码合并基线为 `ca116f2`（包含 `a5ecce8` 与 `8ffcefb`）。片段只截取相关段落；未重新编造数值，也未将未注入的分支改成通过。

**V8 实采摘录** — `v8/s1-holder.txt`，代码 `a5ecce8`。

```text
session  WARN  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, 2026-11-29T15:34:07Z)

[WARN] lock.waiting  session 28438 has waited 17s for AccessExclusiveLock on kb_s1.blocked, blocked by 28415

[SESSION 28415]
  user         system
  database     test
  application  kbdiag_s1_A
  client       local
  type         client backend
  backend      17s
  state        idle in transaction  (for 17s)
  xact         17s
  query        17s
  wait         -
  xid / xmin   1661 / -

[LAST SQL]
  UPDATE kb_s1.blocked SET v=v+1 WHERE id=1;

[BLOCKING (1)]
  PID 28438 | APP kbdiag_s1_B | kb_s1.blocked | AccessExclusiveLock | waited 17s
    > system/test | ALTER TABLE kb_s1.blocked ADD COLUMN extra int;

[HOLDS (2)]
  object              mode
  kb_s1.blocked       RowExclusiveLock
  kb_s1.blocked_pkey  RowExclusiveLock
```

**V9 实采摘录** — `v9/s6-live-session.txt`，代码 `8ffcefb`。

```text
session  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, 2026-11-29T15:35:44Z)

[SESSION 35128]
  user         system
  database     test
  application  kbdiag_s1_sql
  client       local
  type         client backend
  backend      8s
  state        active  (for 8s)
  xact         8s
  query        8s
  wait         Timeout:SysSleep
  xid / xmin   - / 2197
  queryid  -7832994552598117597

[SQL]
  select pg_sleep(90), 123456789;

[NEXT]
  kbdiag locks  # global blocking picture
  kbdiag txn  # transaction horizon and prepared transactions
```

实验室为 2c4g VM，压力为 4 个限速客户端、28 秒；未写满磁盘、耗尽连接、制造大规模锁风暴、长时 soak、真实回卷或授权过期。这些分支仍为 not_run 或 L1/L2_only；system 账号注入不能替代独立的 S7 权限矩阵。

### 历史补充：sessions

> **证据基线**：2026-11-29 于本地 `barn` 双版本环境实采（`kes8-node1`：`KingbaseES V008R006C009B0014`，`kes9-node1`：`KingbaseES V009R002C016`，`aarch64`，`database_mode=oracle`）。测试环境实测，不替代客户生产验收；`demo-*` 会话由仿真脚本生成，PID 与时长仅属本次采样。

---

### 1. 什么时候敲它（场景与边界）

登机接到告警后，用于 **3 秒看清当前实例的会话全局与异常 PID**：

- **回答的问题**：
  1. 连接数是谁占的（按 `user / database / application / client` 聚合 Top 10，拆出 `active` 和 `idle_in_txn`）？
  2. 互斥客户端状态水位（`active` / `idle` / `idle in transaction` / `aborted` / `hidden`）和非空闲等待事件分布（`Lock` / `IO` / `LWLock` / `Timeout` / `Client`）如何？
  3. 哪些会话正在长时间执行、事务闲置泄漏（`idle in transaction` 超阈值报 `WARN`）、或正在直接阻塞别人（`blocking N`）？
- **明确不归它管**：
  - 完整多级阻塞树与锁模式明细 → `kbdiag lock`
  - 单个会话的完整保留 SQL、持锁与被阻塞详情 → `kbdiag session <pid>`
  - 最老 `xmin` 视界元凶与未提交 2PC → `kbdiag txn`
  - **注意 `OK` 边界**：`session` 的 `verdict` 仅判定 `session.idle_in_txn` 规则（默认 ≥ 300 秒报 `WARN`）；存在锁阻塞时底部会给出 `hint` 引导去 `lock` / `session <pid>`，不能把 `OK` 误读为“没有锁等待”。

---

### 2. 高频用法（直接复制）

```bash
# 1. 默认紧凑视图：全局状态/等待/Top 10 来源 + 非 idle 与持锁客户端会话（按事务时长排）
kbdiag session

# 2. 查正在跑的慢查询（按当前/最后语句开始时长降序）
kbdiag session --state active --sort query

# 3. 只看真正等锁的会话（精确匹配 wait_event_type）
kbdiag session --wait-type Lock

# 4. 按业务应用或库快速定位
kbdiag session --app demo-lock-holder
kbdiag session --session-db kingbase --sql-len 0

# 5. 查事务闲置泄漏（调低告警阈值立刻触发 WARN）
kbdiag session --state idle-in-txn --idle-in-txn-warn 10

# 6. 宽视图（展开 client:port、backend 连接存活时长、V9 queryid）+ 透视背后 SQL
kbdiag session --wide --debug

# 7. 机器可读全量 JSON（所有展示过滤/排序均 text-only，JSON 仅受 --limit 限制）
kbdiag session --json --limit 0
```

| 参数 | 作用域 | 说明 |
|---|---|---|
| `--all` | 仅文本 | 列出全部会话（含普通 `idle` 与后台进程） |
| `--wide` | 仅文本 | 展开 `client:port`、`backend` 连接时长与 V9 `queryid` |
| `--sort xact\|query` | 仅文本 | 按事务时长（默认 `xact`）或当前/最后语句开始时长（`query`）降序，NULL 置后、PID 稳定打平 |
| `--session-user U` / `--session-db D` / `--app A` | 仅文本 | 按会话所属用户、库或精确 `application_name` 过滤（不影响连接参数 `-U`/`-d`） |
| `--state S` | 仅文本 | 按 `active`、`idle`、`idle-in-txn`（含 `aborted`）、`waiting`（任何非空闲等待）过滤 |
| `--wait-type T` | 仅文本 | 按 `wait_event_type` 精确过滤（大小写不敏感，如 `Lock`、`IO`、`LWLock`） |
| `--min-xact-age S` | 仅文本 | 只展示事务时长 ≥ S 秒的会话（`aborted` 事务 `xact` 为空不入选，配合 `--state idle-in-txn` 查看） |
| `--sql-len N` | 仅文本 | SQL 宽度上限：默认**自动适配当前终端宽度**（`TIOCGWINSZ`/`COLUMNS`，非 TTY 默认 120 列），`0` 不截断（仍受 `track_activity_query_size` 限制） |
| `--limit N` | 文本 + JSON | 最多显示/输出 N 行，默认 `50`，`0` 表示全部（拒绝负数） |
| `--idle-in-txn-warn S` | 判定 | `idle in transaction` 超过 S 秒报 `WARN`，默认 `300`（拒绝 `NaN`/`Inf`/负数） |
| `--debug` / `--json` / `--total-timeout` | 全局 | `--debug` 在 stderr 输出 `probe_id`/`variant`/`hash`/SQL/耗时/剩余预算；`--json` 与文本过滤同用时在 stderr 明确提示 |

---

### 3. 背后执行的 SQL 与生产影响

运行 `kbdiag session --debug` 可实时核对本次二进制实际选用的 SQL 变体与 hash：

- **基础采集 SQL（`probe=session.activity`）**：
  - V8 变体：`variant=v8-base` · `hash=949340f798a1`（`queryid` 列返回 `null::text`）
  - V9 变体：`variant=v9-queryid` · `hash=8944e6cd6432`（探测到 `sys_stat_activity.queryid` 存在时自动启用）

```sql
select pid,
       usename::text,
       datname::text,
       application_name,
       host(client_addr),
       backend_type,
       state,
       backend_xid::text,
       backend_xmin::text,
       round(extract(epoch from now() - xact_start)::numeric, 1)::float8 as xact_age_s,
       round(extract(epoch from now() - query_start)::numeric, 1)::float8 as query_age_s,
       round(extract(epoch from now() - state_change)::numeric, 1)::float8 as state_age_s,
       wait_event_type,
       wait_event,
       query,
       client_port,
       round(extract(epoch from now() - backend_start)::numeric, 1)::float8 as backend_age_s,
       queryid::text as queryid   -- V8 变体为 null::text as queryid
from sys_stat_activity
where pid <> sys_backend_pid()
order by xact_age_s desc nulls last, pid
```

- **按需有界采边 SQL（`probe=session.blockers` · `variant=bounded-lock-pids`）**：
  - **仅当**存在 `wait_event_type = 'Lock'` 的可见会话时才执行，且最多查 **50 个去重等锁 PID**（无锁等待时 0 次额外查询；超 50 个时保留全部会话并标 `partial`；无权限时优雅降级为 `?`）：

```sql
select p, sys_blocking_pids(p)
from unnest($1::int[]) as p
```

- **生产影响评估（Tier 0 默认低干扰）**：
  - 单诊断连接、`default_transaction_read_only = on`、`lock_timeout = 500ms`、整命令总超时 `30s`（支持 Ctrl-C/SIGTERM 取消）。
  - 仅读内存视图 `sys_stat_activity`，**不扫描任何业务表、不加对象表锁**；`kes8`/`kes9` 实测单次查询约 20~30ms。
  - **备库行为**：正常可用。
  - **权限要求**：超级用户或 `sys_monitor` 可看全量；无监控权限时他人会话被遮蔽列记入 `redacted[]`、`block` 显示 `?`、无告警时 `verdict` 为 `UNKNOWN`。

---

### 4. 输出怎么看与双版本验证矩阵

#### 实跑样例（`kes8-node1`，13 个仿真业务会话，纯 ASCII 层级排版 + 自适应终端宽度）

```text
sessions  WARN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-11-29T12:44:19Z)

[WARN] session.idle_in_txn  session 9025 has been idle in transaction for 839s
  verify: kbdiag session 9025  # which locks it holds, whether it blocks anyone

[OVERVIEW]
  connected   : 13 client sessions (not counting kbdiag), 1 walsender, 5 background
  states      : active=4, idle-in-txn=2, aborted=1, idle=6
  wait events : Client=3, Lock=2, Timeout=2 (excl. idle Client/Activity)

[BLOCKING FOCUS]
  PID 9028   demo-lock-holder   idle in txn    (13m 59s) -> blocking 2 (9037,9040)
  PID 9010   demo-report-svc    active         (13m 59s) -> blocking 1 (9040)
  PID 9037   demo-lock-waiter1  active         (13m 58s) -> blocking 1 (9040) [blocked by 9028]

[ACTIVE & IN-TXN SESSIONS (7)]
  PID   APP                STATE        XACT     QUERY    STATE_AGE  WAIT                BLOCK
  9009  demo-analytics     active       18m 39s  18m 39s  18m 39s    Timeout:PgSleep     -
    > system/kingbase | select current_database(), pg_sleep(1800);
  9010  demo-report-svc    active       18m 39s  18m 39s  18m 39s    Timeout:PgSleep     blocking 1
    > system/test | /* daily settlement summary */ select count(*), pg_sleep(1800) from public.kbdiag_demo_orders where status in ('NEW', 'PAID');
  9028  demo-lock-holder   idle in txn  18m 39s  18m 39s  18m 39s    Client:ClientRead   blocking 2
    > system/test | update public.kbdiag_demo_orders set status = 'LOCKED' where id = 1;
  9037  demo-lock-waiter1  active       18m 38s  18m 38s  18m 38s    Lock:transactionid  blocking 1; by 9028
    > system/test | update public.kbdiag_demo_orders set amount = amount + 1 where id = 1;
  9040  demo-ddl-waiter2   active       18m 37s  18m 37s  18m 37s    Lock:relation       by 9010,9028,9037
    > system/test | alter table public.kbdiag_demo_orders add column note text;

[TOP SOURCES (8 groups)]
  COUNT  ACT  TXN  USER    DB        APP               CLIENT
  3      0    1    system  test      demo-billing-job  local
  3      0    0    system  test      demo-order-svc    local
  ...

[NEXT]
  - lock blocking detected (sessions verdict only judges idle-in-txn): kbdiag locks
  - inspect top direct blocker: kbdiag session 9028
```

- **关键列解读**：
  - `xact` / `query` / `state_age`：分别是事务开始距今、当前/最后语句开始距今、当前状态持续时长（对 `idle in txn` 看 `state_age`；`aborted` 事务 `xact` 为 `-`）。
  - `block`：`blocking N` 表示直接阻塞了 N 个不同会话（非完整子树，超 50 PID 采边预算时标 `blocking >=N`）；`blocked by <pids>` 表示直接被谁挡住（2PC 显示 `2PC`，不可观察显示 `?`）。

#### 双版本验证矩阵（2026-11-29）

| 环境与构建 | 角色 / 权限 | 已验证项 | 状态 | 尚未实测项 |
|---|---|---|---|---|
| `kes8-node1` (`V008R006C009B0014`) | primary / `system` | 13 会话（慢 SQL、`idle in txn`、`aborted`、3 层锁链）、全部 12 旗标、`--debug` `v8-base` (`949340f798a1`)、非法参数 `64` | `passed` | 备库、`kbdiag_ro`/`sys_monitor` 三权限、50 PID 预算上限 |
| `kes9-node1` (`V009R002C016`) | primary / `system` | `--debug` 自动命中 `v9-queryid` (`8944e6cd6432`)、19 列 JSON 契约一致、非法参数 `64` | `smoke_ok` | 非空 `queryid` 业务样本、备库、三权限矩阵 |

---

### 5. 看到异常下一步做什么

| 观察到的信号 | 下一步命令 |
|---|---|
| 出现 `blocking N` 或 `blocked by ...` | `kbdiag lock`（看全局阻塞关系）或 `kbdiag session <持锁pid>`（看完整保留 SQL 与持锁明细） |
| 出现 `session.idle_in_txn` 告警（WARN） | `kbdiag session <pid>` 核对持锁与 SQL，再运行 `kbdiag txn` 评估对 `xmin` 视界的影响 |
| 大量 `active` 堆在某类等待事件 | `kbdiag session waits` 看全局等待分布，或 `kbdiag session --wait-type <类型>` 筛出具体会话 |
| 连接数逼近上限 | `kbdiag status` 看可用连接水位与主备状态 |

### 历史补充：waits

采集于 2026-09-27（UTC+08），本地 KingbaseES V008R006C009B0014 主节点和备节点，数据库 `test`。工具是 Go 版源码提交 `93bf65d` 编译的 `~/kbdiag`（linux/amd64 静态二进制）。这是测试环境实测，不代表生产环境验收。示例里的会话是故障注入脚本造出来的：两个 idle in transaction 的会话、两个在等表锁的会话、一个 `pg_sleep(3600)`。PID、计数与时间只属于本次采样。

### 用法

```text
kbdiag waits [--json]
```

没有自己的参数。连接参数和 [`session`]({{< relref "/docs/reference/session" >}}) 相同。

### 默认输出

```bash
~/kbdiag session waits
echo EXIT_CODE=$?
```

```text
waits  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-09-27T13:35:18+08:00)

not idle: 5
  wait               state                sessions  pids
  Lock:relation      active               2         1045724 1046007
  Client:ClientRead  idle in transaction  2         1045715 1045809
  Timeout:PgSleep    active               1         1046088

not shown: 3 idle, 8 background
EXIT_CODE=0
```

- `not idle` 把在干活的会话按等待事件和状态分组，`session` 是个数，`pids` 列出是哪些。人数最多的组在前，因为要找的就是扎堆；人数相同时 `active` 在前。
- `Lock:relation`：两个会话在等表锁；谁挡的、等了多久看 [`lock`]({{< relref "/docs/reference/lock" >}})。
- `Client:ClientRead` 加 `idle in transaction`：会话开着事务，在等客户端发下一条语句。
- `Timeout:PgSleep` 是注入的 `pg_sleep`。active 却没有等待事件的会话写 `(running)`：在 CPU 上，或者这段代码没有埋点。
- `pids` 最多列 10 个，其余写 `... (+N)`，`--json` 里是全的。
- `not shown` 给不列出来的计数：`idle` 的会话不回答"卡在哪"；后台进程在主循环里空闲（任何 `Activity` 类等待，比如没东西可发的 walsender、两次 checkpoint 之间的 checkpointer）也不回答。后台进程卡在真正的等待上（比如 checkpointer 等 `IO:DataFileSync`）照样列出，状态写 `(background)`。

没有阈值，也没有参数：同样是 10 个会话等 IO，对一个库是事故，对另一个库是常态，所以 waits 只报告不判定。等锁太久由 `lock` 判。

空闲的主库：

```bash
~/kbdiag session waits
echo EXIT_CODE=$?
```

```text
waits  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-09-27T13:34:44+08:00)

not idle: 0

not shown: 3 idle, 8 background
EXIT_CODE=0
```

主库忙的时候，追赶中的 walsender 可能以 `IO:WALRead` 之类的等待出现，属正常。

### 在备库上

```bash
~/kbdiag session waits
echo EXIT_CODE=$?
```

```text
waits  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-09-27T13:37:21+08:00)

not idle: 1
  wait           state   sessions  pids
  Lock:advisory  active  1         599825

not shown: 3 idle, 4 background
EXIT_CODE=0
```

### 权限不足

用没有监控角色的 `kbdiag_ro` 连接：

```bash
PGPASSWORD=... ~/kbdiag --host 127.0.0.1 -U kbdiag_ro waits
echo EXIT_CODE=$?
```

```text
waits  UNKNOWN  (KingbaseES V008R006C009B0014, primary, kbdiag_ro@remote, 2026-09-27T13:35:27+08:00)

not idle: 0

not shown: 1 background, 15 hidden (state unknown)
redacted: 15 rows of wait.summary hide wait, state (insufficient_privilege; grant sys_monitor)
EXIT_CODE=3
```

- 别的用户的会话看不到等待事件和状态，不知道是不是 idle，所以计成 `hidden (state unknown)`，不算作 idle。关了 `track_activities` 的会话出于同样原因计成 `untracked (state unknown)`。
- 有看不到的会话，kbdiag 就不能说没人在等，所以结论是 UNKNOWN，退出码 3。授予 `sys_monitor` 后可以看全。

### JSON

`--json` 包含所有分组（包括 idle 和后台进程的），PID 列表是全的：`wait_event_type`、`wait_event`、`state`、`session`、`pids`。

### 退出码

| 退出码 | 含义 |
|---|---|
| 0 | OK |
| 3 | UNKNOWN：数据没采到或看不到 |
| 64 | 用法错误 |
| 69 | 连不上数据库 |

[返回使用手册]({{< relref "/docs/reference" >}})

## 5. 看到异常下一步做什么

| 观察到的信号 | 下一步 |
|---|---|
| 会话在等锁 | `kbdiag lock --tree` 查看完整阻塞链 |
| 等待集中于某类事件 | `kbdiag session waits` 查看等待分布 |
| 操作有阶段进度 | `kbdiag progress` 查看阶段与剩余工作 |
| 长事务或旧 xmin | `kbdiag txn` 检查活动和 prepared 事务 |
