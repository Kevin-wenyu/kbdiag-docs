---
title: "space：文件系统与数据库空间"
description: "核对数据/WAL/表空间文件系统、数据库大小及 WAL 保留线索。"
weight: 15
---

> **证据基线**：已在 barn 的 KES V8/V9 主备节点完成命令 smoke test；精确 build、实测范围和未覆盖分支见第 4 节。仅将明确列出的命令路径标为 `passed`；未覆盖场景仍为 `L1/L2_only` 或 `not_applicable`。

---

## 1. 什么时候敲它（场景与边界）

`kbdiag space` 汇总数据目录、`sys_wal`、各表空间目录所在文件系统（同一文件系统合并）、WAL 文件数量/大小、各数据库和表空间大小。磁盘 `statfs` 只在本机连接可用；远程运行时 `space.disk` 为 `not_applicable`。

唯一空间 FAIL 规则：数据目录或 WAL 目录所在文件系统可用空间小于一个 WAL segment，按文件系统报 `space.disk_full`。其他数据只展示；未采到、远程磁盘不适用或权限遮蔽时不应视为 OK。

---

## 2. 高频用法（直接复制）

```bash
kbdiag space
kbdiag space --json
kbdiag --host /tmp -p 54321 space
```

本机 Unix socket 可读取本机文件系统。主机名/端口可能经过转发；确认连接确实落在数据库主机后再依赖磁盘结果。

---

## 3. 背后执行的 SQL 与生产影响

文件系统空间由本机 `statfs` 获取；WAL、数据库和表空间账读取数据库系统视图/目录。只读采集，不遍历业务表内容，也不清理 WAL/归档文件。

可用空间门槛是一个 WAL segment，而不是固定百分比。WAL 目录大小要与 `max_wal_size`、`wal_keep_segments`、复制槽和归档状态一起解释；仅超过单个软上限并不能证明异常。某表空间读取失败不应覆盖其余目录的结论。

---

## 4. 输出怎么看与双版本验证矩阵

先按 filesystem 合并行检查 data/WAL/tablespace 的总量和可用量，再看 WAL 文件数/大小、数据库和表空间大小。远程 `not_applicable` 与权限导致的 skipped/redacted 不同。若数据目录或 WAL 目录所在盘可用量低于一个 WAL segment，会出现 FAIL。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; 实机 `space` 通过（exit 0）；以 OS 用户 `kingbase`、数据库用户 `system` 采集本机 statfs/WAL/data 信息。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 实机 `space` 通过（exit 0）；以 OS 用户 `kingbase`、数据库用户 `system` 采集本机 statfs/WAL/data 信息。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; 实机 `space` 通过（exit 0）；以 OS 用户 `kingbase`、数据库用户 `system` 采集本机 statfs/WAL/data 信息。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 实机 `space` 通过（exit 0）；以 OS 用户 `kingbase`、数据库用户 `system` 采集本机 statfs/WAL/data 信息。 |
| 远程 `space.disk` | `not_applicable` | 本机 statfs 不适用。 |

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 数据/WAL 文件系统低于一个 WAL segment | `kbdiag wal` 核对 WAL 与 checkpoint，再按运维流程释放空间 |
| WAL 体量持续偏大 | `kbdiag ha slots` 查保留槽，`kbdiag wal archive` 查归档积压 |
| 表空间空间不足 | 核对该表空间目录挂载、容量和所在文件系统 |
| 远程 disk 为 not_applicable | 在数据库主机本地运行后再评估文件系统 |
