---
title: "关于 kbdiag"
description: "定位、验证版本与运行边界。"
weight: 10
---

## 定位 {#purpose}

kbdiag 将 KingbaseES 系统证据整理为结论、支撑事实和下一条诊断命令，服务 DBA、运维人员与脚本，覆盖会话、锁、事务视界、负载、存储和复制。

## 运行条件 {#requirements}

单个 Linux amd64/arm64 静态二进制直连数据库协议；数据库主机无需 ksql、Go 运行时或常驻 agent。支持 **KES V8R6 + V9**；保留的实验室证据标明 `V008R006C009B0014` 和 `V009R002C016`。按实际视图、列、模式与 xid 宽度选择 SQL 变体，不猜版本号。repmgr 可选，由 `cluster` 独立处理。

## 运行边界 {#boundaries}

诊断连接只读，使用 500ms 锁等待超时、总预算与取消机制。kbdiag 不修复、不终止会话、不在线执行 EXPLAIN ANALYZE。主动选择有限 exact-size 查询时可能获取关系锁，启用前请阅读 object 卡。

`point`、`counter`、`delta`、`estimate` 表示不同证据时态。缺失和遮蔽会明确展示，已见 FAIL 不能掩盖覆盖缺口。单次执行是快照，不是持续监控。`check --html` 生成 0600 权限、零 JavaScript 的离线静态文件，默认不含原始 SQL。

## 证据与下一步 {#next}

各卡注明节点、build、权限与故障覆盖；主库注入不能算备库验收，`L1/L2_only`、`not_run` 持续保留。冻结的 shell 版本与 Go v2 工具分开维护。

[开始第一次检查]({{< relref "/docs/get-started" >}})
