---
title: "inst：实例、参数与授权"
description: "查看实例完整版本/模式、待重启参数及授权有效期、MAC 和连接上限。"
weight: 210
---

> **证据基线**：已在 barn 的 KES V8/V9 主备节点完成命令 smoke test；精确 build、实测范围和未覆盖分支见第 4 节。仅将明确列出的命令路径标为 `passed`；未覆盖场景仍为 `L1/L2_only` 或 `not_applicable`。

---

## 1. 什么时候敲它（场景与边界）

`kbdiag inst` 查看实例摘要，含完整服务端版本和 `database_mode`；`inst params` 查看变更参数及 `pending_restart`；`inst license` 检查授权期限、绑定 MAC 和最大连接数。它们只读当前连接到的实例，主备节点授权需分别检查。

授权到期后 KES 当前进程可能继续运行，但下一次启动可能失败；`pending_restart` 表示参数要重启后生效，不代表工具会替你重启或修改参数。

---

## 2. 高频用法（直接复制）

```bash
kbdiag inst
kbdiag inst params
kbdiag inst license
kbdiag inst --json
```

用全局连接参数连接目标节点。授权 MAC、路径及参数来源可能属于敏感运维信息，应按组织规则保存和分享输出。

---

## 3. 背后执行的 SQL 与生产影响

只读实例身份、配置来源和授权信息；不执行 `ALTER SYSTEM`、reload 或 restart。权限不足时参数来源文件/超级用户专属值可能被遮蔽，结论不会把缺失信息当作未配置。

`inst` 摘要展示完整版本与模式以支持能力判断；license 每个节点独立读取本机授权文件。MAC 是授权绑定字段，不应公开传播。

---

## 4. 输出怎么看与双版本验证矩阵

先核对完整版本、实例角色与模式。`pending_restart=true` 表示当前运行值尚未采用重启所需设置；对照来源和维护窗口再安排变更。授权剩余天数：过期 FAIL，30 天内 WARN，永久授权显示 permanent；MAC/最大连接数用于核对授权绑定和容量边界。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; 实机 `inst`、`inst params`、`inst license` 通过（exit 0）；未触发 pending-restart 和授权过期边界（`L1/L2_only`）。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 实机 `inst`、`inst params`、`inst license` 通过（exit 0）；未触发 pending-restart 和授权过期边界（`L1/L2_only`）。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; 实机 `inst`、`inst params`、`inst license` 通过（exit 0）；未触发 pending-restart 和授权过期边界（`L1/L2_only`）。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 实机 `inst`、`inst params`、`inst license` 通过（exit 0）；未触发 pending-restart 和授权过期边界（`L1/L2_only`）。 |

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 参数 pending_restart | 核对参数来源与变更计划，在批准窗口安排重启 |
| 授权即将到期/已过期 | 联系授权管理员核验文件和节点；不要直接复制其他节点授权 |
| MAC 不匹配或连接上限异常 | 核对节点网卡绑定和授权连接额度，联系供应商/管理员 |
| 版本/模式与预期不同 | 核对连接目标，比较完整版本和 `database_mode` |
