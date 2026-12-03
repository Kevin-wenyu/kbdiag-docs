---
title: "cluster：repmgr 集群拓扑与同步模式"
description: "默认连接 esrep 库核对 repmgr 节点拓扑、本节点角色一致性、repmgr.conf 同步配置及最近事件。"
weight: 160
---

默认连接 `esrep` 库读取外部 repmgr 元数据，对照数据库真实恢复角色识别当前节点，检查本机 `repmgr.conf` 同步策略，并展示最近事件。只读检查：不提升主库、不重连节点，也不跨机访问。

## 用法

```bash
kbdiag cluster
kbdiag cluster --events-limit 0
kbdiag cluster --json
```

## 常用参数

| 参数 | 说明 |
|---|---|
| `-d <db>` | 指定读取 repmgr 元数据的库名（默认优先选择 `esrep`） |
| `--events-limit <n>` | 限制文本输出的事件条数（默认 `5`，`0` 显示全部已采集事件） |
| `--json` | 输出结构化 JSON（`cluster.nodes`、`cluster.sync`、`cluster.events`、`inst.downstreams`） |

## 判定与输出解读

- **`FAIL`（`exit=2`）**：存在双主（`cluster.split_brain`）或 repmgr 记录与实例真实恢复角色冲突（`cluster.role_mismatch`）。
- **`WARN`（`exit=1`）**：备库未挂上主库（`cluster.follower_detached`）、节点处于非活跃状态（`cluster.node_inactive`），或 `repmgr.conf` 要求同步模式但 `synchronous_standby_names` 为空/未恢复（`cluster.sync_degraded`）。
- **`UNKNOWN`（`exit=3`）**：目标库无 `repmgr` schema、权限不足（如 `kbdiag_ro`）或无法读取本机 `repmgr.conf`；终端较窄时 `[NODES]` 与 `[EVENTS]` 会自动切换为紧凑卡片格式。

## 实测示例（KES V9 主库，80 列）

```text
cluster  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, db=esrep,
    2026-12-03T03:48:08Z)
[IDENTIFICATION]
  local identification: recovery role=primary matched the single active primary
    in repmgr.nodes (fallback; no repmgrd ID/primary_slot_name match)
[NODES]
  2  (repmgr metadata in database esrep)
  id  name   type     upstream  active  priority  location  slot
  1   node1  primary  -         yes     100       default   repmgr_slot_1
  2   node2  standby  node1     yes     100       default   repmgr_slot_2
  this node is node1: repmgr says primary, the database is a primary
  attached here: node2
[SYNCHRONOUS]
  repmgr.conf                async  (/data/kingbase/app/Server/bin/../etc/repmgr
    .conf)
  synchronous_standby_names  (empty: asynchronous)
[EVENTS]
  showing 3 of 20 collected (latest first; --events-limit 0 shows all collected)
  2026-11-28T00:04:35Z  node1  child_node_reconnect  ok=yes
    standby node "node2" (ID: 2) has reconnected after 1384 seconds
```

## 关联命令

- `kbdiag repl` — 查看内核流复制连接与回放延迟
- `kbdiag slots` — 检查承载集群备库的物理/逻辑复制槽
- `kbdiag wal` — 查看 WAL 保留与归档状态
