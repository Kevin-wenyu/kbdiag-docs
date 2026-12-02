---
title: "txn"
description: "排查长事务、未完成的两阶段提交（2PC）与最老 xmin/xid 视界持有者。"
weight: 50
---

列出未提交长事务与孤立两阶段提交（`2PC`），并综合会话、2PC 与复制槽定位卡住 vacuum 推进的最老视界源头。

## 常用命令

```bash
kbdiag txn                              # 活动事务、2PC 与最老视界持有者
kbdiag txn --xact-warn 600 --prepared-warn 600
kbdiag txn --limit 20                   # 控制显示条数（0 不限制；判定覆盖全量）
kbdiag txn --json                       # 查看完整 XID 与未转义的原始 2PC GID
```

- `--xact-warn`（默认 `300` 秒）与 `--prepared-warn`（默认 `900` 秒）控制告警阈值。
- 备库看不到主库两阶段提交，输出会显式标注 `txn.prepared: not_applicable`，查 2PC 需连接主库。

## 输出示例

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

- **视界排序口径**：`[OVERVIEW]` 与 `[OPEN TRANSACTIONS]` / `[NEXT]` 保持一致，优先定位最老事务视界；相同视界下实际事务持有者（`backend_xid`）优先于仅持快照者（`backend_xmin`）。
- **2PC 安全边界**：未向协调者或业务确认最终结果前，不盲目执行提交或回滚；若 GID 含控制字符，从 `kbdiag txn --json` 读取原值。

## 告警规则与下一步

| 现象 / 触发条件 | 级别 | 下一步 |
|---|---|---|
| 未提交事务时长 `>= 300s`（`--xact-warn`） | `WARN` | `kbdiag session <pid>` |
| Prepared 2PC 滞留 `>= 900s`（`--prepared-warn`） | `WARN` | 联系协调者确认 + `kbdiag txn --json` |
| 最老视界由复制槽持有（`slot ... xmin`） | 提示 | `kbdiag slots` |
