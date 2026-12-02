---
title: "session"
description: "查看活跃与阻塞会话、钻取单个 PID 的 SQL 与锁，或按等待事件聚合。"
weight: 30
aliases: ["/docs/reference/sessions/", "/docs/reference/waits/"]
---

从三个视角排查实例会话：`session`（总览与活跃/阻塞列表）、`session <pid>`（单会话完整 SQL、等待与持锁），以及 `session waits`（等待事件分布）。

## 常用命令

```bash
kbdiag session                          # 总览 + 活跃、事务中及持锁阻塞会话
kbdiag session --app order-svc          # 按应用过滤（默认仍隐藏普通 idle）
kbdiag session --all --wide             # 含 idle/后台进程，并展开 client:port 与 queryid
kbdiag session 91166                    # 钻取单个 PID（完整 SQL、等锁/阻塞与持锁）
kbdiag session waits                    # 按等待事件统计当前活跃与等待会话
```

- `--app`、`--session-user`、`--session-db` 只过滤列表，不影响顶部全局统计与 JSON；需要查看普通 `idle` 会话时加 `--state idle` 或 `--all`。
- 常用过滤与排序：`--state active|idle|idle-in-txn|waiting`、`--wait-type Lock|IO|...`、`--min-xact-age <秒>`、`--sort xact|query`、`--limit <条数>`。

## 输出示例

```text
sessions  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    2026-12-02T14:29:41Z)

[OVERVIEW]
  connected   : 3 client sessions (not counting kbdiag), 7 background
  states      : active=2, idle-in-txn=1
  wait events : Client=1, Lock=1, Timeout=1 (excl. idle Client/Activity)
  blocking    : 1 direct blocker -> 1 waiting session
                (sessions verdict judges idle-in-txn only)

[BLOCKING FOCUS]
  PID 91166  kbdiag_day2_holder idle in txn    (2s) -> blocking 1 (91169)

[ACTIVE & IN-TXN SESSIONS (3)]
  PID    STATE        XACT  QUERY  WAIT                BLOCK
  91166  idle in txn  2s    2s     Client:ClientRead   blocking 1
    > system/test (kbdiag_day2_holder) | UPDATE public.kb_sess_day2 SET val=...
  91169  active       2s    2s     Lock:transactionid  by 91166
    > system/test (kbdiag_day2_waiter) | UPDATE public.kb_sess_day2 SET val=...
```

- **`session <pid>`**：展示完整 SQL（`idle in transaction` 标 `[LAST SQL]` 并注明 SQL 已结束但事务未提交）、`[WAITING FOR]`、`[BLOCKING]`、`[HOLDS]` 及上游阻塞者跳转命令。
- **`session waits`**：将主循环空闲的 `walsender` / 后台进程与真实等待分开统计；非监控账号返回 `UNKNOWN`（退出码 `3`），明确标出可见数与未知数，不报假 `0`。

## 告警规则与下一步

| 现象 / 触发条件 | 级别 | 下一步 |
|---|---|---|
| `idle in transaction` 超过 `300s`（`--idle-in-txn-warn`） | `WARN` | `kbdiag session <pid>` |
| 存在锁阻塞（`[BLOCKING FOCUS]`） | 提示 / 详情标 `WARN` | `kbdiag lock --tree`、`kbdiag session <阻塞PID>` |
| `session <pid>` 等锁超过 `10s`（`--lock-wait-warn`） | `WARN` | `kbdiag lock --tree`、`kbdiag txn` |
