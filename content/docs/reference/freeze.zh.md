---
title: "freeze：事务号与多事务冻结余量"
linkTitle: "freeze"
description: "检查全实例各库 XID/MXID 年龄与冻结上限对照，并按最老年龄列出当前库关系。"
weight: 110
---

检查全实例各库 `datfrozenxid` / `datminmxid` 年龄及当前库关系 `relfrozenxid` / `relminmxid` 年龄；只读检查，绝不执行 `VACUUM FREEZE`。

## 用法

```bash
kbdiag freeze
kbdiag freeze --schema app --limit 20
kbdiag -d otherdb freeze
kbdiag freeze --json
```

## 常用参数

| 参数 | 说明 |
|---|---|
| `--schema name` | 按 schema 过滤表列表；库级冻结评估始终覆盖全实例全部数据库 |
| `--all-schemas` | 展示当前库全部 schema 的表（与默认表覆盖范围一致；与 `--schema` 互斥） |
| `--limit N` | 最多展示 N 张最老关系（默认 `20`，`0` 不限制；库级判定覆盖全部库） |
| `--json` | 输出结构化 JSON（`freeze.limits`、`freeze.databases`、`freeze.tables`） |

## 判定与输出解读

- **`FAIL`（`exit=2`）**：在 32 位 XID 内核（如 KES V8）上，库级 XID 或 MXID 年龄已达硬停写线（`2146483647` / `2147483547`），可能需单用户模式维护。
- **`WARN`（`exit=1`）**：库级年龄超过 `autovacuum_freeze_max_age` 或 `autovacuum_multixact_freeze_max_age`，说明防回卷 autovacuum 到期或受阻。
- **`UNKNOWN`（`exit=3`）**：未能完整采集 `freeze.limits`、`freeze.databases` 或 `freeze.tables`。
- **64 位 XID 说明**：在 KES V9 64 位 XID 实例上会自动识别类型宽度并跳过 PG12 32 位停写线（`xid stop limit: 64-bit xid`）。

## 实测示例（KES V9 主库节选，80 列）

```text
freeze  OK  (KingbaseES V009R002C016, primary, system@local,
    endpoint=/tmp/.s.KINGBASE.54321, db=test, 2026-12-06T15:17:51Z)

SCOPE
-----
  schemas=all (current database; pass --schema to narrow tables)

LIMITS
------
  autovacuum_freeze_max_age           : 10000000000
  autovacuum_multixact_freeze_max_age : 20000000000
  xid stop limit                      : 64-bit xid (32-bit PG12 stop limit not
    applicable)

DATABASES
---------
  count : 7
  name        xid age  of freeze max  mxid age  xids left
  ----------  -------  -------------  --------  ---------
  esrep        145141             0%         0          -
  kingbase     145141             0%         0          -
  oneta_demo   145141             0%         0          -
  security     145141             0%         0          -
  template0    145141             0%         0          -
  template1    145141             0%         0          -
  test         145141             0%         0          -

TABLES IN TEST
--------------
  count : 174 (oldest first)
  row 1
    relation    : information_schema.sql_features
    kind        : table
    xid age     : 145141
    mxid age    : 0
    heap (est.) : 56 kB
  ...
```

## 关联命令

- [`kbdiag vacuum`]({{< relref "/docs/reference/vacuum" >}}) — 排查当前库死元组与 autovacuum 禁用表
- [`kbdiag txn`]({{< relref "/docs/reference/txn" >}}) — 排查压低冻结视界的长事务或未提交 2PC
- [`kbdiag slots`]({{< relref "/docs/reference/slots" >}}) — 排查阻塞视界推进的复制槽 `xmin`
