---
title: "sessions：会话总览与分诊"
description: "连接水位、状态与等待事件分布、Top 来源，以及活跃/等待/阻塞/长事务会话一览。"
weight: 10
---

> **证据基线**：2026-11-29 于本地 `barn` 双版本环境实采（`kes8-node1`：`KingbaseES V008R006C009B0014`，`kes9-node1`：`KingbaseES V009R002C016`，`aarch64`，`database_mode=oracle`）。测试环境实测，不替代客户生产验收；`demo-*` 会话由仿真脚本生成，PID 与时长仅属本次采样。

---

## 1. 什么时候敲它（场景与边界）

登机接到告警后，用于 **3 秒看清当前实例的会话全局与异常 PID**：

- **回答的问题**：
  1. 连接数是谁占的（按 `user / database / application / client` 聚合 Top 10，拆出 `active` 和 `idle_in_txn`）？
  2. 互斥客户端状态水位（`active` / `idle` / `idle in transaction` / `aborted` / `hidden`）和非空闲等待事件分布（`Lock` / `IO` / `LWLock` / `Timeout` / `Client`）如何？
  3. 哪些会话正在长时间执行、事务闲置泄漏（`idle in transaction` 超阈值报 `WARN`）、或正在直接阻塞别人（`blocking N`）？
- **明确不归它管**：
  - 完整多级阻塞树与锁模式明细 → `kbdiag locks`
  - 单个会话的完整保留 SQL、持锁与被阻塞详情 → `kbdiag session <pid>`
  - 最老 `xmin` 视界元凶与未提交 2PC → `kbdiag txn`
  - **注意 `OK` 边界**：`sessions` 的 `verdict` 仅判定 `session.idle_in_txn` 规则（默认 ≥ 300 秒报 `WARN`）；存在锁阻塞时底部会给出 `hint` 引导去 `locks` / `session <pid>`，不能把 `OK` 误读为“没有锁等待”。

---

## 2. 高频用法（直接复制）

```bash
# 1. 默认紧凑视图：全局状态/等待/Top 10 来源 + 非 idle 与持锁客户端会话（按事务时长排）
kbdiag sessions

# 2. 查正在跑的慢查询（按当前/最后语句开始时长降序）
kbdiag sessions --state active --sort query

# 3. 只看真正等锁的会话（精确匹配 wait_event_type）
kbdiag sessions --wait-type Lock

# 4. 按业务应用或库快速定位
kbdiag sessions --app demo-lock-holder
kbdiag sessions --session-db kingbase --sql-len 0

# 5. 查事务闲置泄漏（调低告警阈值立刻触发 WARN）
kbdiag sessions --state idle-in-txn --idle-in-txn-warn 10

# 6. 宽视图（展开 client:port、backend 连接存活时长、V9 queryid）+ 透视背后 SQL
kbdiag sessions --wide --debug

# 7. 机器可读全量 JSON（所有展示过滤/排序均 text-only，JSON 仅受 --limit 限制）
kbdiag sessions --json --limit 0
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

## 3. 背后执行的 SQL 与生产影响

运行 `kbdiag sessions --debug` 可实时核对本次二进制实际选用的 SQL 变体与 hash：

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

## 4. 输出怎么看与双版本验证矩阵

### 实跑样例（`kes8-node1`，13 个仿真业务会话，纯 ASCII 层级排版 + 自适应终端宽度）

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

### 双版本验证矩阵（2026-11-29）

| 环境与构建 | 角色 / 权限 | 已验证项 | 状态 | 尚未实测项 |
|---|---|---|---|---|
| `kes8-node1` (`V008R006C009B0014`) | primary / `system` | 13 会话（慢 SQL、`idle in txn`、`aborted`、3 层锁链）、全部 12 旗标、`--debug` `v8-base` (`949340f798a1`)、非法参数 `64` | `passed` | 备库、`kbdiag_ro`/`sys_monitor` 三权限、50 PID 预算上限 |
| `kes9-node1` (`V009R002C016`) | primary / `system` | `--debug` 自动命中 `v9-queryid` (`8944e6cd6432`)、19 列 JSON 契约一致、非法参数 `64` | `smoke_ok` | 非空 `queryid` 业务样本、备库、三权限矩阵 |

---

## 5. 看到异常下一步做什么

| 观察到的信号 | 下一步命令 |
|---|---|
| 出现 `blocking N` 或 `blocked by ...` | `kbdiag locks`（看全局阻塞关系）或 `kbdiag session <持锁pid>`（看完整保留 SQL 与持锁明细） |
| 出现 `session.idle_in_txn` 告警（WARN） | `kbdiag session <pid>` 核对持锁与 SQL，再运行 `kbdiag txn` 评估对 `xmin` 视界的影响 |
| 大量 `active` 堆在某类等待事件 | `kbdiag waits` 看全局等待分布，或 `kbdiag sessions --wait-type <类型>` 筛出具体会话 |
| 连接数逼近上限 | `kbdiag status` 看可用连接水位与主备状态 |
