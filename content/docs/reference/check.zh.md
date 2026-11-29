---
title: "check：九域健康巡检"
description: "一次有界只读巡检，并生成可离线分享的静态 HTML 报告。"
weight: 195
---

> **实测基线（2026-11-29）**：V8/V9 已完成 S1–S6、S8、S9 真实注入与受控压力；S7 权限/兼容矩阵见同日独立只读验证。第 4 节按节点标明范围，主库注入不算作备库注入。摘录保留真实 PID/计数，敏感值已脱敏；时间点数据不是固定阈值。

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

HTML 默认隐私模式会隐藏原始 SQL。输出文件使用 0600 权限、同目录临时文件和原子重命名；确认目标目录权限后再分享报告。

---

## 3. 背后执行的 SQL 与生产影响

`check` 复用同一组有界、只读 probe，覆盖九个健康域；不会为了 HTML 再跑一遍 SQL。单项角色不适用显示 `not_applicable`，采集失败/跳过与 redacted 分别列出。命令有总预算，不遍历业务表或对象大小。

HTML 完全静态：零 JavaScript、零 CDN/外部字体/网络链接；CSP 为 `default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none'`。内容通过 Go `html/template` 转义，默认隐藏原始 SQL，文件以 0600 原子写入。

---

## 4. 输出怎么看与双版本验证矩阵

先看 overall verdict 和九域矩阵。`covered` 表示该域证据足以采集；missing、skipped、error 或 redacted 会说明判断边界；`not_applicable` 是角色/环境不适用，不参与判定。FAIL/WARN 与覆盖缺失可以同时存在。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S8：inactive slot 加含合成敏感字面量的活动 SQL；check 为 WARN/1、覆盖 9/9；HTML 0600、无 script、严格 CSP，默认隐藏 SQL、raw 选项显式显示；S9 验证 10 秒预算与 SIGINT；最终 OK/0。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 最终 check 为 OK/0、覆盖 9/9；保留此前 HTML smoke；未在备库注入 S8；表级 vacuum 不在这份有界九域总览内。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S8：inactive slot 加含合成敏感字面量的活动 SQL；check 为 WARN/1、覆盖 9/9；HTML 0600、无 script、严格 CSP，默认隐藏 SQL、raw 选项显式显示；S9 验证 10 秒预算与 SIGINT；最终 OK/0。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 最终 check 为 OK/0、覆盖 9/9；保留此前 HTML smoke；未在备库注入 S8；表级 vacuum 不在这份有界九域总览内。 |


### 4.1 真实输出示例与证据范围

来源为本机 `/tmp/kbdiag-live-examples/v8/` 与 `v9/` 的干净捕获；已核对 text/JSON/退出码。代码合并基线为 `ca116f2`（包含 `a5ecce8` 与 `8ffcefb`）。片段只截取相关段落；未重新编造数值，也未将未注入的分支改成通过。

**V8 实采摘录** — `v8/s8-check.txt`，代码 `a5ecce8`。

```text
[OVERVIEW]
  WARN | 0 FAIL, 1 WARN | covered 9/9 | missing 0
  KingbaseES V008R006C009B0014 | primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:34:48Z

[FINDINGS]
  WARN slot.inactive
    replication slot kbdiag_w2_slot is inactive, retaining no WAL

[DOMAIN MATRIX]
  DOMAIN | STATUS | VERDICT | SUMMARY | DRILLDOWN
  connections | ok | OK | no WARN/FAIL findings | kbdiag sessions
  license | ok | OK | no WARN/FAIL findings | kbdiag license
  disk | ok | OK | no WARN/FAIL findings | kbdiag space
  replication | ok | OK | no WARN/FAIL findings | kbdiag repl
  slots | ok | WARN | replication slot kbdiag_w2_slot is inactive, retaining no WAL | kbdiag slots
  archive | ok | OK | no WARN/FAIL findings | kbdiag archive
  freeze | ok | OK | no WARN/FAIL findings | kbdiag freeze
  locks | ok | OK | no WARN/FAIL findings | kbdiag locks
  txn | ok | OK | no WARN/FAIL findings | kbdiag txn
```

**V9 实采摘录** — `v9/s8-check.txt`，代码 `8ffcefb`。

```text
[OVERVIEW]
  WARN | 0 FAIL, 1 WARN | covered 9/9 | missing 0
  KingbaseES V009R002C016 | primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:33:08Z

[FINDINGS]
  WARN slot.inactive
    replication slot kbdiag_w2_slot is inactive, retaining no WAL

[DOMAIN MATRIX]
  DOMAIN | STATUS | VERDICT | SUMMARY | DRILLDOWN
  connections | ok | OK | no WARN/FAIL findings | kbdiag sessions
  license | ok | OK | no WARN/FAIL findings | kbdiag license
  disk | ok | OK | no WARN/FAIL findings | kbdiag space
  replication | ok | OK | no WARN/FAIL findings | kbdiag repl
  slots | ok | WARN | replication slot kbdiag_w2_slot is inactive, retaining no WAL | kbdiag slots
  archive | ok | OK | no WARN/FAIL findings | kbdiag archive
  freeze | ok | OK | no WARN/FAIL findings | kbdiag freeze
  locks | ok | OK | no WARN/FAIL findings | kbdiag locks
  txn | ok | OK | no WARN/FAIL findings | kbdiag txn
```

S8 的活动 SQL 用于隐私验证，本身未达到默认告警阈值；这里预期只有 slot.inactive。默认 HTML 隐藏原始 SQL，并非只遮蔽字面量。两种 HTML 均为 0600、无 script、严格 CSP；只有显式 --html-raw-sql 才显示合成标记。表级 autovacuum 禁用需运行 maint vacuum。

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 某域 missing/skipped/error | 先恢复该 probe 的权限、角色适用条件或连接，再重跑 check |
| 域被标 redacted | 核对权限与 `sys_monitor` 需求，不把遮蔽当成空结果 |
| 出现 WARN/FAIL | 按 finding 的 evidence 和 next 到对应子命令复核 |
| 要分享 HTML | 核对默认脱敏内容和 0600 权限；不要把原始敏感信息加入报告 |
