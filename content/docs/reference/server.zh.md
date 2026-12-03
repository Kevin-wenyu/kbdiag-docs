---
title: "server：实例摘要、参数与授权检查"
description: "查看完整版本与兼容模式、非默认及待重启（pending_restart）参数、授权剩余天数及绑定 MAC/连接上限。"
weight: 170
aliases: ["/docs/reference/inst/", "/docs/reference/params/", "/docs/reference/license/"]
---

聚合实例摘要（`server`）、非默认与 `pending_restart` 参数（`server params`）以及授权有效期与绑定信息（`server license`）。只读检查：不修改参数、不执行 reload 或重启。

## 用法

```bash
kbdiag server
kbdiag server params
kbdiag server license
kbdiag server --json
```

## 常用参数

| 参数 | 说明 |
|---|---|
| `--json` | 输出结构化 JSON（`inst.identity`、`inst.info`、`params.changed`、`license.info`） |

## 判定与输出解读

- **`FAIL`（`exit=2`）**：`license.expired`（进程暂可继续运行，但下次重启会失败）；主备节点各自读取本机授权，需分别核对。
- **`WARN`（`exit=1`）**：`license.expiring`（30 天内到期）或 `params.pending_restart`（参数变更需重启后生效；生成的回退 SQL 对含点号/关键字参数及反斜杠值已做安全转义）。
- **`UNKNOWN`（`exit=3`）**：探针失败或权限不足（即使无可见配置文件行，缺少超管或 `sys_read_all_settings` 激活权限仍记为 `UNKNOWN`）。
- **隐私提示**：`license` 文本与 JSON 会原样展示 `license.dat` 路径和绑定 `mac`（不自动遮蔽 `[REDACTED]`），对外分享前请自行脱敏。

## 实测示例（KES V9 主库，80 列）

```text
params  OK  (KingbaseES V009R002C016, primary, system@local,
    endpoint=/tmp/.s.KINGBASE.54321, 2026-12-03T04:05:00Z)
[PENDING RESTART]
  0
[CHANGED]
  45 parameters not at their default (sources other than default, override and
    this connection)
  ...
  archive_command = exit 0
    source=configuration file  file=kingbase.conf:236
  archive_mode = always
    source=configuration file  file=kingbase.conf:234
```

```text
[LICENSE]
  left             171 days
  file             /data/kingbase/app/KESRealPro/V009R002C016/Server/bin/../../l
    icense.dat
  product          KingbaseES
  version          V009
  validity         180
  mac              00:00:00:00:00:00
  max connections  0
  KES checks the license only when the instance starts
  note: file path and MAC are shown verbatim (not redacted); scrub before sharing
```

## 关联命令

- `kbdiag check` — 一次性巡检连接数与授权等九个核心域
- `kbdiag session` — 对照 `max_connections` 查看当前会话明细
- `kbdiag status` — 检查实例运行时长、主备角色与磁盘状态
