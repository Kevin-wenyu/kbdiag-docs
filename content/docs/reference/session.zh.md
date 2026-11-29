---
title: "session：会话总览与 PID 钻取"
description: "先看活动会话，再查看单个 PID 的 SQL、等待、锁与执行进度。"
weight: 20
---

> **实测基线（2026-11-29）**：V8/V9 已完成 S1–S6、S8、S9 真实注入与受控压力；S7 权限/兼容矩阵见同日独立只读验证。第 4 节按节点标明范围，主库注入不算作备库注入。摘录保留真实 PID/计数，敏感值已脱敏；时间点数据不是固定阈值。

---

## 1. 什么时候敲它（场景与边界）

从 `sessions` 或 `locks` 找到可疑 PID 后，用 `session <pid>` 查看该会话快照：身份、当前/最后 SQL、等待、持有/等待的锁，以及适用时的执行进度。它只观察当前状态，不会取消会话或执行 SQL。

等待分布用 `kbdiag waits`；正在运行的操作阶段用 `kbdiag progress`；锁树用 `kbdiag lock --tree`；xmin 视界用 `kbdiag txn`。快照会变化，PID 也可能在再次采集前结束。

---

## 2. 高频用法（直接复制）

```bash
kbdiag session
kbdiag session --wide
kbdiag session 12345
kbdiag session 12345 --json
kbdiag waits
kbdiag progress
```

`session` 不带 PID 时显示总览（别名 `sessions`），`session <pid>` 钻取单个后端；`session waits` 和 `session progress` 为实例级视图。使用全局连接参数（如 `--host`、`-p`、`-U`、`-d`）连接目标实例。

---

## 3. 背后执行的 SQL 与生产影响

命令读取会话活动、锁与可用的进度视图，不扫描业务表、不执行会话 SQL。诊断连接为只读并受命令预算约束；权限不足时敏感列会遮蔽，不能把 `?` 当作空值。`--debug` 可查看 SQL 模板和采集元数据。

等待和 progress 是不同视图，进度仅在对应操作正在运行且服务端提供相关行时出现。命令不会因看到慢 SQL 而自动运行 `EXPLAIN`。

---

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

---

## 5. 看到异常下一步做什么

| 观察到的信号 | 下一步 |
|---|---|
| 会话在等锁 | `kbdiag lock --tree` 查看完整阻塞链 |
| 等待集中于某类事件 | `kbdiag waits` 查看等待分布 |
| 操作有阶段进度 | `kbdiag progress` 查看阶段与剩余工作 |
| 长事务或旧 xmin | `kbdiag txn` 检查活动和 prepared 事务 |
