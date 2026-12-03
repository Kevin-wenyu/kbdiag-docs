---
title: "txn：长事务、2PC 与最老视界诊断"
linkTitle: "txn"
description: "排查长事务、未完成的两阶段提交（2PC）与最老 xmin/xid 视界持有者。"
weight: 50
---

列出未提交长事务与孤立两阶段提交（`2PC`），并综合会话、`2PC` 与复制槽定位卡住 vacuum 推进的最老视界源头。只读安全：绝不自动提交、回滚或终止事务。

## 用法

```bash
kbdiag txn                              # 活动事务、2PC 与最老视界持有者
kbdiag txn --xact-warn 600 --prepared-warn 600
kbdiag txn --limit 20                   # 控制显示条数（0 不限；判定覆盖全量）
kbdiag txn --json                       # 查看完整 XID 与原始 2PC GID
```

## 常用参数

| 参数 | 说明 |
|---|---|
| `--xact-warn <秒>` | 活动事务触发 `WARN` 的时长阈值（默认 `300` 秒） |
| `--prepared-warn <秒>` | 两阶段提交（`2PC`）触发 `WARN` 的滞留阈值（默认 `900` 秒） |
| `--limit <N>` | 限制展示的活动事务条数（`0` 不限制；`2PC` 事务不截断，且判定覆盖全量事务） |
| `--json` | 输出结构化 JSON（含原始 64 位 XID 与原始 `2PC` GID） |

## 判定与输出解读

- **`WARN`（`exit=1`）**：未提交事务达到 `--xact-warn`（`txn.long`，默认 `300` 秒）或 `2PC` 滞留达到 `--prepared-warn`（`txn.prepared`，默认 `900` 秒）。
- **`UNKNOWN`（`exit=3`）**：`session.activity` 被遮蔽/失败或主库 `txn.prepared` 查询失败。
- **视界排序与备库口径**：`[OVERVIEW]` 将 `backend_xid`、`backend_xmin`、`2PC` XID 与复制槽 `xmin` 拉齐比较，同值时实际事务持有者优先于仅持快照者；备库上 `txn.prepared` 标为 `not_applicable`，查 `2PC` 需连接主库。处置 `2PC` 前须先向协调者确认最终结果。

## 实测示例（KES V9 主库，通过 `--xact-warn 1 --prepared-warn 1` 触发，80 列）

```text
txn  WARN  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321,
    2026-12-02T15:14:41Z)

[WARN] txn.long  session 92181 has had a transaction open for 2s, now idle in
  transaction
  verify: kbdiag session 92181  # what it is running, which locks it holds,
    whether it blocks anyone

[WARN] txn.prepared  two-phase transaction kbdiag_txn_2pc_day3 prepared 1s ago
  and not finished, holding back the vacuum horizon
  verify: kbdiag txn --json  # check the 2PC coordinator in database test for
    the intended outcome before COMMIT PREPARED or ROLLBACK PREPARED

[OVERVIEW]
  oldest observed xid/xmin : 6641
  +- horizon holder : slot repmgr_slot_2 xmin

[OPEN TRANSACTIONS]
  open : 2 | hidden/untracked without visible xid : 0
  +- PID 92181 | idle in transaction | xact 2s
     > xid=6681 xmin=- | system/test
     > UPDATE public.kb_txn_day3 SET val='held' WHERE id=1;
  +- PID 92179 | idle in transaction | xact 2s
     > xid=- xmin=6681 | system/test
     > SELECT count(*) FROM public.kb_txn_day3;

[PREPARED TRANSACTIONS]
  prepared : 1
  Check the 2PC coordinator before deciding to commit or roll back.
  +- 2PC | xid 6682 | age 1s
     > gid=kbdiag_txn_2pc_day3 | system/test

[NEXT]
  - inspect horizon/transaction: kbdiag session 92181
  - inspect slot horizon: kbdiag slots
  - check 2PC coordinator before commit/rollback: kbdiag txn --json
```

## 关联命令

- [`kbdiag session`]({{< relref "/docs/reference/session" >}}) — 查看长事务 PID 的当前/历史 SQL 与持锁情况
- [`kbdiag slots`]({{< relref "/docs/reference/slots" >}}) — 排查卡住 `xmin` / `catalog_xmin` 推进的复制槽
- [`kbdiag vacuum`]({{< relref "/docs/reference/vacuum" >}}) / [`kbdiag freeze`]({{< relref "/docs/reference/freeze" >}}) — 评估长事务造成的死元组与事务号年龄影响
