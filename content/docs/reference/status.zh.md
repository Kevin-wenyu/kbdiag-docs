---
title: "status"
description: "查看实例版本、角色、复制、会话活跃度、授权与本机磁盘概况。"
weight: 10
---

登机后的第一条命令，一屏确认实例当前角色、连接余量、会话活跃度、授权期限、主备复制延迟和本机数据盘空间。

## 常用命令

```bash
kbdiag status                                   # 本机 socket 连接（含磁盘检查）
kbdiag -h 10.10.10.22 -p 54321 -U system status # 远程连接
kbdiag status --json                            # JSON 输出
```

- `-h` 指定主机或 socket 目录，查看帮助请用 `--help`。
- 远程连接读不到目标主机磁盘，顶部 `[COVERAGE]` 会明确提示磁盘未检查，避免误判为磁盘健康。

## 输出示例

```text
status  OK  (KingbaseES V009R002C016, primary, oracle, system@local,
    endpoint=/tmp/.s.KINGBASE.54321, 2026-12-02T08:27:16Z)
[INSTANCE]
  uptime       2d 23h  (since 2026-11-29 09:11:19)
  data_dir     /data/kingbase/data  (port 54321)
  connections  2 / 97  (max 100, reserved 3)
  activity     0 active, 0 waiting, 0 idle-in-txn
  license      172d remaining
[REPLICATION]
  downstreams  1
  name   address      state      sync   replay_lag
  node2  10.10.10.22  streaming  async  0 bytes
[STORAGE]
  databases    5, total 26 GB  (largest: oneta_demo 26 GB)
  data_disk    31 GB / 128 GB used (24%), 97 GB free
```

- **备库**会在 `[REPLICATION]` 显示上游地址、槽位、回放状态（`active`/`paused`）与回放延迟。
- **非监控账号**看不到他人会话时返回 `UNKNOWN`（退出码 `3`），并在 `[REDACTED]` 标明被遮蔽字段。

## 告警规则与下一步

| 现象 / 触发条件 | 级别 | 下一步 |
|---|---|---|
| 普通用户连接耗尽 | `FAIL` | `kbdiag session` |
| 本机数据盘 `>= 90%` / `>= 95%` | `WARN` / `FAIL` | `kbdiag space`、`kbdiag wal` |
| 备库无 WAL receiver、断开或回放暂停 | `WARN` | 备库跑 `kbdiag repl`，主库跑 `kbdiag slots` |
| 授权剩余 `<= 30` 天 / 已过期 | `WARN` / `FAIL` | `kbdiag server license` |
