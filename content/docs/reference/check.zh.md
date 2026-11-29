---
title: "check：九域健康巡检"
description: "一次有界只读巡检，并生成可离线分享的静态 HTML 报告。"
weight: 195
---

> **证据基线**：已在 barn 的 KES V8/V9 主备节点完成命令 smoke test；精确 build、实测范围和未覆盖分支见第 4 节。仅将明确列出的命令路径标为 `passed`；未覆盖场景仍为 `L1/L2_only` 或 `not_applicable`。

---

## 1. 什么时候敲它（场景与边界）

登机后用 `kbdiag check` 快速巡检九个域：connections、license、disk、replication、slots、archive、freeze、locks、txn。输出显式区分 `covered`、缺失/`missing`、`not_applicable` 和 redacted；缺数据不会被包装成健康。

需要交接或留档时用 `check --html <file>` 生成静态离线报告。报告不增加 SQL 采集，也不修复问题。

---

## 2. 高频用法（直接复制）

```bash
kbdiag check
kbdiag check --json
kbdiag check --html ./patrol.html
```

HTML 默认隐私模式会遮蔽 SQL 字面量。输出文件使用 0600 权限、同目录临时文件和原子重命名；确认目标目录权限后再分享报告。

---

## 3. 背后执行的 SQL 与生产影响

`check` 复用同一组有界、只读 probe，覆盖九个健康域；不会为了 HTML 再跑一遍 SQL。单项角色不适用显示 `not_applicable`，采集失败/跳过与 redacted 分别列出。命令有总预算，不遍历业务表或对象大小。

HTML 完全静态：零 JavaScript、零 CDN/外部字体/网络链接；CSP 为 `default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none'`。内容通过 Go `html/template` 转义，默认遮蔽 SQL 字面量，文件以 0600 原子写入。

---

## 4. 输出怎么看与双版本验证矩阵

先看 overall verdict 和九域矩阵。`covered` 表示该域证据足以采集；missing、skipped、error 或 redacted 会说明判断边界；`not_applicable` 是角色/环境不适用，不参与判定。FAIL/WARN 与覆盖缺失可以同时存在。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; 实机 `check`、`check --html` 通过（exit 0），九域均 covered。HTML 权限为 `0600`，含严格 CSP、无 `<script>` 且解析成功；未注入 WARN/FAIL 覆盖场景（`L1/L2_only`）。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 实机 `check`、`check --html` 通过（exit 0），九域均 covered。HTML 权限为 `0600`，含严格 CSP、无 `<script>` 且解析成功；未注入 WARN/FAIL 覆盖场景（`L1/L2_only`）。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; 实机 `check`、`check --html` 通过（exit 0），九域均 covered。HTML 权限为 `0600`，含严格 CSP、无 `<script>` 且解析成功；未注入 WARN/FAIL 覆盖场景（`L1/L2_only`）。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 实机 `check`、`check --html` 通过（exit 0），九域均 covered。HTML 权限为 `0600`，含严格 CSP、无 `<script>` 且解析成功；未注入 WARN/FAIL 覆盖场景（`L1/L2_only`）。 |

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 某域 missing/skipped/error | 先恢复该 probe 的权限、角色适用条件或连接，再重跑 check |
| 域被标 redacted | 核对权限与 `sys_monitor` 需求，不把遮蔽当成空结果 |
| 出现 WARN/FAIL | 按 finding 的 evidence 和 next 到对应子命令复核 |
| 要分享 HTML | 核对默认脱敏内容和 0600 权限；不要把原始敏感信息加入报告 |
