---
title: "读懂证据"
description: "ASCII 布局、结论、覆盖、作用域与保留的实验室证据。"
weight: 10
---

## 布局

下面是**结构示意，不是实采输出**。ASCII 方括号、分隔符与 `+-` 分支便于终端阅读。部分详情视图以简短的命令/结论首行开始，域视图从 `[OVERVIEW]` 开始；较长的 build 与目标信息可另起上下文行。

```text
[OVERVIEW]
  <VERDICT> | <operation ID>
  <role> | <user>@<location> | <collected_at> | db=<database>
[FINDINGS]
  <level> <finding_id>: <symptom>
[NEXT]
  kbdiag session <pid>
```
即使规范 CLI 为 `server`，operation ID 仍可能保留 `inst.summary` 等历史名。脚本应使用稳定 JSON 字段与 finding ID，不解析终端措辞。

## 结论、作用域与缺失证据

先核对实际目标、时间戳与覆盖，再读行数据。`point` 是瞬时快照，`counter` 是重置后累计，`delta` 比较采样，`estimate` 是估算。未知重置时间会限制解释；当前库表级检查不能外推其他库。

`redacted[]` 记录权限遮蔽，`skipped`、`error` 表示未采集，`not_applicable` 表示角色或环境不适用。FAIL/WARN 可以决定总体结论，但缺失证据仍须展示。`?` 不是零，`-` 也不能证明健康。

## 真实 V8/V9 证据

实战卡保留有日期的脱敏采集和精确 build/节点矩阵，原始标签与命令建议不改写，避免把编辑输出伪装成新实测；当前规范用法见各卡第 2 节。11 月 29 日 S8 的 `check` 采集在两个主库均记录不活动槽、WARN/1、covered 9/9。这是实验室证据，不是生产验证；不能据此声称注入过回卷、磁盘耗尽或授权过期。

[查看真实 check 采集]({{< relref "/docs/reference/check" >}}) · [查看真实 session 采集]({{< relref "/docs/reference/session" >}})

## JSON 与下一步

运行 `kbdiag check --json` 或 `kbdiag session <pid> --json`。报告包含 `command`、`verdict`、`context`、`findings`、`data`、`redacted`，需要核对每个 probe 的状态、列、行与截断情况。CLI 改名后 JSON operation ID 仍兼容。`[NEXT]` 与 finding 的 verify 动作指向下一步诊断；建议 SQL 只供人工审阅，绝不自动执行。

[返回快速入门]({{< relref "/docs/get-started" >}})
