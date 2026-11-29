---
title: "space：文件系统与数据库空间"
description: "核对数据/WAL/表空间文件系统、数据库大小及 WAL 保留线索。"
weight: 15
---

> **实测基线（2026-11-29）**：V8/V9 已完成 S1–S6、S8、S9 真实注入与受控压力；S7 权限/兼容矩阵见同日独立只读验证。第 4 节按节点标明范围，主库注入不算作备库注入。摘录保留真实 PID/计数，敏感值已脱敏；时间点数据不是固定阈值。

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
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S5：inactive slot 场景下磁盘/WAL/库/表空间视图 OK/0；压力前检查可用空间大于 2 GiB；未注入磁盘写满。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 保留此前 space smoke；未在备库写满磁盘；无法本地读取目标文件系统时远端 statfs 为 not_applicable。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S5：inactive slot 场景下磁盘/WAL/库/表空间视图 OK/0；压力前检查可用空间大于 2 GiB；未注入磁盘写满。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 保留此前 space smoke；未在备库写满磁盘；无法本地读取目标文件系统时远端 statfs 为 not_applicable。 |
| 远程 `space.disk` | `not_applicable` | 本机 statfs 不适用。 |


### 4.1 真实输出示例与证据范围

来源为本机 `/tmp/kbdiag-live-examples/v8/` 与 `v9/` 的干净捕获；已核对 text/JSON/退出码。代码合并基线为 `ca116f2`（包含 `a5ecce8` 与 `8ffcefb`）。片段只截取相关段落；未重新编造数值，也未将未注入的分支改成通过。

**V8 实采摘录** — `v8/s5-space.txt`，代码 `a5ecce8`。

```text
[OVERVIEW]
  OK | space
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:34:41Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[DISK]
  1 filesystem
  holds                used     size    free    use
  data_directory, wal  7743 MB  128 GB  120 GB  6%
[WAL]
  6 files, 80 MB
  max_wal_size       1024 MB
  wal_keep_segments  0 bytes  (0 x 16 MB)
```

**V9 实采摘录** — `v9/s5-space.txt`，代码 `8ffcefb`。

```text
[OVERVIEW]
  OK | space
  primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:32:26Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[DISK]
  1 filesystem
  holds                used   size    free   use
  data_directory, wal  31 GB  128 GB  97 GB  24%
[WAL]
  63 files, 992 MB
  max_wal_size       1024 MB
  wal_keep_segments  0 bytes  (0 x 16 MB)
```

实验室为 2c4g VM，压力为 4 个限速客户端、28 秒；未写满磁盘、耗尽连接、制造大规模锁风暴、长时 soak、真实回卷或授权过期。这些分支仍为 not_run 或 L1/L2_only；system 账号注入不能替代独立的 S7 权限矩阵。

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 数据/WAL 文件系统低于一个 WAL segment | `kbdiag wal` 核对 WAL 与 checkpoint，再按运维流程释放空间 |
| WAL 体量持续偏大 | `kbdiag ha slots` 查保留槽，`kbdiag wal archive` 查归档积压 |
| 表空间空间不足 | 核对该表空间目录挂载、容量和所在文件系统 |
| 远程 disk 为 not_applicable | 在数据库主机本地运行后再评估文件系统 |
