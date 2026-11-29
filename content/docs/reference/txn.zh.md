---
title: "txn：事务与 xmin 视界"
description: "找出长事务、prepared 事务及持有最老 xmin 的线索。"
weight: 200
---

> **实测基线（2026-11-29）**：V8/V9 已完成 S1–S6、S8、S9 真实注入与受控压力；S7 权限/兼容矩阵见同日独立只读验证。第 4 节按节点标明范围，主库注入不算作备库注入。摘录保留真实 PID/计数，敏感值已脱敏；时间点数据不是固定阈值。

---

## 1. 什么时候敲它（场景与边界）

当 vacuum 无法推进、表 freeze age 升高或有长事务告警时运行 `kbdiag txn`。它汇总当前活动事务和 prepared 2PC，并帮助识别最老 xid/xmin 视界持有者；长事务和 prepared 事务按阈值报 WARN，不自动回滚或提交。

备库看不到主库的 prepared 事务，该部分是 `not_applicable`，应到主库查询。视界线索需结合复制槽与会话核实，不能仅凭最老年龄断定根因。

---

## 2. 高频用法（直接复制）

```bash
kbdiag txn
kbdiag txn --xact-warn 600 --prepared-warn 600
kbdiag txn --json
```

`--xact-warn` 和 `--prepared-warn` 分别设置长事务及 prepared 事务告警秒数；`--limit` 限制显示行数，不会改变视界判断范围。

---

## 3. 背后执行的 SQL 与生产影响

只读活动会话、prepared transaction 及相关视界信息；不扫描业务表、不修改事务。受权限遮蔽的会话字段保持 redacted/UNKNOWN，不能当作没有持有者。

在备库，主库 prepared 事务明确为 `not_applicable`。事务号年龄遵循服务端版本能力；V9 可使用 64 位 xid，不能按 V8 32 位范围截断或推断。命令不执行 rollback、commit-prepared 或其他修复。

---

## 4. 输出怎么看与双版本验证矩阵

区分活动事务和已 prepare 但尚未结束的 2PC。最老 xid/xmin 是可能压住 vacuum horizon 的线索；检查 owner、database、年龄和 transaction 标识，并结合 replication slot、会话状态排查。没有可见记录不等于具备完整权限。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S2：真实长事务与 PREPARE TRANSACTION，测试阈值显式设为 1 秒，两项均 WARN/1；独立 SQL 核对 PID/xmin；回滚清理后 OK/0。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; S2：txn 为 OK/0，prepared probe 为 not_applicable；备库无法查看主库 2PC；最终干净 txn 通过。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S2：真实长事务与 PREPARE TRANSACTION，测试阈值显式设为 1 秒，两项均 WARN/1；独立 SQL 核对 PID/xmin；回滚清理后 OK/0。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; S2：txn 为 OK/0，prepared probe 为 not_applicable；备库无法查看主库 2PC；最终干净 txn 通过。 |
| standby / prepared 部分 | `not_applicable` | 主库 2PC 不会出现在备库视图；本次备库 probe 确认此状态。 |


### 4.1 真实输出示例与证据范围

来源为本机 `/tmp/kbdiag-live-examples/v8/` 与 `v9/` 的干净捕获；已核对 text/JSON/退出码。代码合并基线为 `ca116f2`（包含 `a5ecce8` 与 `8ffcefb`）。片段只截取相关段落；未重新编造数值，也未将未注入的分支改成通过。

**V8 实采摘录** — `v8/s2-txn.txt`，代码 `a5ecce8`。

```text
txn  WARN  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, 2026-11-29T15:36:05Z)

[WARN] txn.long  session 32072 has had a transaction open for 4s, now idle in transaction
  verify: kbdiag session 32072  # what it is running, which locks it holds, whether it blocks anyone

[WARN] txn.prepared  two-phase transaction kbdiag_s2 prepared 2s ago and not finished, holding back the vacuum horizon
  fix: ROLLBACK PREPARED 'kbdiag_s2'  # check with the application whether to commit (COMMIT PREPARED) or roll back; run it connected to database test, outside a transaction block

[OVERVIEW]
  oldest observed xid/xmin : 1681
  +- horizon holder : 2PC kbdiag_s2
  +- horizon holder : backend PID 32072 xmin
  incomplete : slot.list not collected
  > an older horizon holder may exist

[OPEN TRANSACTIONS]
  open : 1 | hidden/untracked without visible xid : 0
  +- PID 32072 | idle in transaction | xact 4s
     > xid=- xmin=1681 | system/test
     > SELECT count(*) FROM sys_class;

[PREPARED TRANSACTIONS]
  prepared : 1
  +- 2PC | xid 1681 | age 2s
     > gid=kbdiag_s2 | system/test

[NEXT]
  - inspect horizon/transaction: kbdiag session 32072
  - verify 2PC owner and outcome: kbdiag txn --json
  - inspect lock impact: kbdiag lock --tree
```

**V9 实采摘录** — `v9/s2-txn.txt`，代码 `8ffcefb`。

```text
txn  WARN  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, 2026-11-29T15:34:49Z)

[WARN] txn.long  session 32153 has had a transaction open for 5s, now idle in transaction
  verify: kbdiag session 32153  # what it is running, which locks it holds, whether it blocks anyone

[WARN] txn.prepared  two-phase transaction kbdiag_s2 prepared 3s ago and not finished, holding back the vacuum horizon
  fix: ROLLBACK PREPARED 'kbdiag_s2'  # check with the application whether to commit (COMMIT PREPARED) or roll back; run it connected to database test, outside a transaction block

[OVERVIEW]
  oldest observed xid/xmin : 2190
  +- horizon holder : backend PID 32153 xid
  +- horizon holder : backend PID 32153 xmin
  incomplete : slot.list not collected
  > an older horizon holder may exist

[OPEN TRANSACTIONS]
  open : 1 | hidden/untracked without visible xid : 0
  +- PID 32153 | idle in transaction | xact 5s
     > xid=2190 xmin=2190 | system/test
     > select * from kb_s1.tx;

[PREPARED TRANSACTIONS]
  prepared : 1
  +- 2PC | xid 2191 | age 3s
     > gid=kbdiag_s2 | system/test

[NEXT]
  - inspect horizon/transaction: kbdiag session 32153
  - verify 2PC owner and outcome: kbdiag txn --json
  - inspect lock impact: kbdiag lock --tree
```

**V9 实采摘录** — `v9/s2-standby.txt`，代码 `8ffcefb`。

```text
[PREPARED TRANSACTIONS]
  txn.prepared: not_applicable
  > a standby cannot see the primary's two-phase transactions: run kbdiag txn on the primary
```

实验室为 2c4g VM，压力为 4 个限速客户端、28 秒；未写满磁盘、耗尽连接、制造大规模锁风暴、长时 soak、真实回卷或授权过期。这些分支仍为 not_run 或 L1/L2_only；system 账号注入不能替代独立的 S7 权限矩阵。

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 长事务持有 xmin | `kbdiag session <pid>` 检查会话和等待 |
| prepared 事务年龄过长 | 记录 gid/owner/database，联系事务所有者确认处置 |
| freeze horizon 被压住 | `kbdiag slots` 检查槽，再核对旧事务和 hot_standby_feedback |
| 备库显示 2PC not_applicable | 到主库运行 `kbdiag txn` |
