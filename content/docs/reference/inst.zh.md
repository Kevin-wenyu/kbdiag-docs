---
title: "inst：实例、参数与授权"
description: "查看实例完整版本/模式、待重启参数及授权有效期、MAC 和连接上限。"
weight: 210
---

> **实测基线（2026-11-29）**：V8/V9 已完成 S1–S6、S8、S9 真实注入与受控压力；S7 权限/兼容矩阵见同日独立只读验证。第 4 节按节点标明范围，主库注入不算作备库注入。摘录保留真实 PID/计数，敏感值已脱敏；时间点数据不是固定阈值。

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
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; 合并后二进制 inst/identity 实测 OK/0；保留此前 params/license smoke 和 S7 权限证据；未注入 pending restart 或授权过期。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 保留此前 inst/params/license smoke；未在备库新增重启或授权故障注入。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; 合并后二进制 inst/identity 实测 OK/0；保留此前 params/license smoke 和 S7 权限证据；未注入 pending restart 或授权过期。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 保留此前 inst/params/license smoke；未在备库新增重启或授权故障注入。 |


### 4.1 真实输出示例与证据范围

来源为本机 `/tmp/kbdiag-live-examples/v8/` 与 `v9/` 的干净捕获；已核对 text/JSON/退出码。代码合并基线为 `ca116f2`（包含 `a5ecce8` 与 `8ffcefb`）。片段只截取相关段落；未重新编造数值，也未将未注入的分支改成通过。

**V8 实采摘录** — `v8/polish-inst.txt`，代码 `ca116f2`。

```text
[OVERVIEW]
  OK | inst.summary
  KingbaseES V008R006C009B0014 | primary | system@local | 2026-11-29T15:47:48Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[INST.IDENTITY]
  ok, 1 rows
  full_version=KingbaseES V008R006C009B0014 on aarch64-unknown-linux-gnu, compiled by gcc (GCC) 4.8.5 20150623
    (NeoKylin 4.8.5-36), 64-bit | server_version_num=120001 | database_mode=oracle | role=primary
[INST.INFO]
  ok, 1 rows
  version=V008R006C009B0014 | start_time=2026-11-29T09:11:14Z | uptime_s=23793.4 | connections=1 | max_connections=100
    | superuser_reserved_connections=3 | data_directory=/data/kingbase/data | port=54321 | usable_connections=97
```

**V9 实采摘录** — `v9/polish-inst.txt`，代码 `ca116f2`。

```text
[OVERVIEW]
  OK | inst.summary
  KingbaseES V009R002C016 | primary | system@local | 2026-11-29T15:47:52Z
[FINDINGS]
  No WARN/FAIL findings in collected evidence; check probe coverage below.
[INST.IDENTITY]
  ok, 1 rows
  full_version=KingbaseES V009R002C016 | server_version_num=120001 | database_mode=oracle | role=primary
[INST.INFO]
  ok, 1 rows
  version=V009R002C016 | start_time=2026-11-29T09:11:19Z | uptime_s=23792.9 | connections=2 | max_connections=100 |
    superuser_reserved_connections=3 | data_directory=/data/kingbase/data | port=54321 | usable_connections=97
```

实验室为 2c4g VM，压力为 4 个限速客户端、28 秒；未写满磁盘、耗尽连接、制造大规模锁风暴、长时 soak、真实回卷或授权过期。这些分支仍为 not_run 或 L1/L2_only；system 账号注入不能替代独立的 S7 权限矩阵。

---

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 参数 pending_restart | 核对参数来源与变更计划，在批准窗口安排重启 |
| 授权即将到期/已过期 | 联系授权管理员核验文件和节点；不要直接复制其他节点授权 |
| MAC 不匹配或连接上限异常 | 核对节点网卡绑定和授权连接额度，联系供应商/管理员 |
| 版本/模式与预期不同 | 核对连接目标，比较完整版本和 `database_mode` |
