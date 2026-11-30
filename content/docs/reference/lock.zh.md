---
title: "lock：阻塞树与 DDL 队列"
description: "查看锁等待、阻塞树和 DDL 队列前置者。"
weight: 40
aliases: ["/docs/reference/locks/"]
---

> 历史证据保留原始命令名、operation ID、PID 和计数；其中旧入口不是当前推荐用法。当前规范用法见第 2 节；JSON operation ID 保持兼容。没有重跑的分支不会因页面改名升级为通过。

## 1. 什么时候敲它（场景与边界）

当业务请求排队、DDL 等待或会话显示 `Lock` 等待时，使用 `kbdiag lock` 找等待者与阻塞者；`--tree` 展开关系，`lock <pid>` 钻取某会话相关锁。队列里更早的 DDL 请求可能挡住后续请求，即使它尚未直接持锁，因此要检查队列前置者。

本命令提供诊断证据，不会终止会话、杀锁或自动执行 DDL。单会话详情见 `kbdiag session <pid>`，prepared transaction 见 `kbdiag txn`。

## 2. 高频用法（直接复制）

```bash
kbdiag lock
kbdiag lock --tree
kbdiag lock 12345
kbdiag lock --table app.orders
kbdiag lock --tree --limit 100
```

使用全局连接参数连接目标实例。`--tree` 展示阻塞层级；有限 `--limit` 控制显示量，不应将截断结果误认为全量阻塞关系。

## 3. 背后执行的 SQL 与生产影响

命令只读锁和活动会话视图，使用单条诊断连接，不扫描业务表，也不请求锁管理操作。排队分析需要区分直接持锁者、等待者以及更早的队列请求；不同锁模式的兼容关系决定实际阻塞链。

权限或采集能力不足时，报告会标记遮蔽/缺失证据。`--debug` 可检查 SQL 模板、采集状态与耗时；不会对数据库做自动修复。

## 4. 输出怎么看与双版本验证矩阵

从树的根部找直接 blocker，再沿 waiter 分支看影响范围。若 DDL waiter 排在队列中较早位置，继续查它前面的请求；“当前没有持锁者”不等于后续请求不会被队列顺序挡住。`lock <pid>` 可补充该 PID 的局部锁信息。

| 节点 | 验证状态 | 精确 build / 实测范围 |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S1：真实 DDL 前驱与 SELECT 排队，lock/PID/table/holder 返回 1，清理后 0。V8 原始队列为旧平面排版；合并后无 PID tree 路由已复验。 |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; 保留此前无阻塞 smoke；未在备库注入 DDL 链；大规模锁风暴仍为 L1/L2_only。 |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S1：真实 DDL 前驱与 SELECT 排队，lock/PID/table/holder 返回 1，清理后 0。V9 修复后树形层级、DDL 前驱与诱饵过滤均实测。 |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; 保留此前无阻塞 smoke；未在备库注入 DDL 链；大规模锁风暴仍为 L1/L2_only。 |


### 4.1 真实输出示例与证据范围

来源为本机 `/tmp/kbdiag-live-examples/v8/` 与 `v9/` 的干净捕获；已核对 text/JSON/退出码。代码合并基线为 `ca116f2`（包含 `a5ecce8` 与 `8ffcefb`）。片段只截取相关段落；未重新编造数值，也未将未注入的分支改成通过。

**V8 实采摘录** — `v8/s1-tree.txt`，代码 `a5ecce8`。

```text
[OVERVIEW]
  waiting : 3 sessions, 3 lock requests

[BLOCKERS]
  +- PID 28438 | blocks 2 sessions
     > queued ahead for [DDL queue predecessor] kb_s1.blocked AccessExclusiveLock
  +- PID 28415 | blocks 1 sessions
     > kb_s1.blocked RowExclusiveLock

[WAITING]
  +- PID 28438 | waited 14s | by 28415
     > AccessExclusiveLock | kb_s1.blocked
  +- PID 28461 | waited 14s | by 28438
     > AccessShareLock | kb_s1.blocked
  +- PID 28484 | waited 13s | by 28438
     > AccessShareLock | kb_s1.blocked
```

**V9 实采摘录** — `v9/s1-tree.txt`，代码 `8ffcefb`。

```text
[OVERVIEW]
  waiting : 4 sessions, 4 lock requests

[BLOCKING TREE]
  +- PID 51515 [root holder]
     > kb_s1.lock_t AccessShareLock
  | +- PID 51627 [DDL queue predecessor]
     > queued ahead for [DDL queue predecessor] kb_s1.lock_t AccessExclusiveLock
  | | +- PID 51739
  | | +- PID 51851
  +- PID 51963 [root holder]
     > kb_s1.decoy AccessShareLock
  | +- PID 52075

[WAITING]
  +- PID 51627 | waited 23s | by 51515
     > AccessExclusiveLock | kb_s1.lock_t
  +- PID 51739 | waited 21s | by 51627
     > AccessShareLock | kb_s1.lock_t
  +- PID 51851 | waited 19s | by 51627
     > AccessShareLock | kb_s1.lock_t
  +- PID 52075 | waited 15s | by 51963
     > AccessExclusiveLock | kb_s1.decoy
```

V8 原始输出包含真实 DDL 队列，但仍为旧 BLOCKERS 排版：不带 PID 的参数路由缺陷随后在 8ffcefb 修复。V9 示例为修复后实测树形。合并后二进制也已在 V8 验证空 BLOCKING TREE。PID/表过滤只限定显示链，全局 findings 与 JSON 保留完整证据。

### 历史补充：早期手册样本

2026-09-26 V8 实验室原始摘录；旧 locks 标签保持原样，不代表当前布局。

```text
locks  WARN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-09-26T19:41:41+08:00)

[WARN] lock.waiting  session 803890 has waited 14s for AccessShareLock on public.kbdiag_inj_lock, blocked by 803881
  verify: kbdiag session 803881  # what the blocking session is doing

blockers: 1
  pid     blocks  holds
  803881  1       public.kbdiag_inj_lock AccessExclusiveLock

waiting: 1
  pid     object                  wants            waited  blocked by
  803890  public.kbdiag_inj_lock  AccessShareLock  14s     803881
```

## 5. 看到异常下一步做什么

| 观察到的信号 | 下一步 |
|---|---|
| 多层阻塞 | `kbdiag lock --tree` 核对完整链路，再用 `kbdiag session <pid>` 查看会话 |
| DDL 排队 | 找出队首之前的等待请求与其 blocker；先确认维护窗口和业务影响 |
| blocker 是 prepared transaction | `kbdiag txn` 查看 gid 与持续时间 |
| 需要判断事务视界影响 | `kbdiag txn` 检查旧事务和 xmin |
