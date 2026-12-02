---
title: "sql"
description: "按累计消耗排序 SQL，并按有符号 queryid 钻取画像与活跃会话。"
weight: 70
aliases: ["/docs/reference/top/"]
---

基于 `sys_stat_statements` 定位累计开销最高的语句（`sql` / `sql top`），再用有符号 64 位 `queryid` 钻取累计画像并关联当前活跃会话（`sql show`）。全程只读，**绝不在线执行 `EXPLAIN`**。

## 常用命令

```bash
kbdiag sql                                  # 默认按总耗时排序（等同 sql top）
kbdiag sql top --by=calls --limit=20        # 排序：time | mean | calls | io | temp
kbdiag sql top --sql-db=app --sql-user=app  # 过滤库/用户，并在 NEXT 中透传条件
kbdiag sql show --id=-8006383000735440858   # 指定有符号 64 位 queryid
kbdiag sql show -- -8006383000735440858     # 负数位置参数前需加 --
```

- `--sql-db` 与 `--sql-user` 用于筛选语句所属库和用户（不同于连接参数 `-d`/`-U`），筛选范围直接显示在输出内。
- 统计值自上次重置以来持续累计；若当前 `track=none`，视图内可能仍保留此前收集或其余会话覆盖设置下的历史记录。

## 输出示例

```text
sql.show  OK  (primary, system@local, endpoint=/tmp/.s.KINGBASE.54321, db=test,
    2026-12-02T15:23:05Z)

[PROFILE]
  +- queryid=555503969233108775; cumulative since statistics reset (reset time
     unknown)
  +- scope filter: sql_db=test sql_user=system
  +- dbid=14753 userid=10 queryid=555503969233108775
  |  database=test user=system
  |  calls=1 total=1.25 s mean=1.25 s max=1.25 s rows=1
  |  shared hit=866 read=0 temp written=0 blocks
  |  SQL: SELECT pg_sleep($1) FROM public.kb_sql_day3 WHERE id = $2

[ACTIVE]
  +- current active sessions; separate from cumulative counters
  +- dbid=14753 userid=10 queryid=555503969233108775 pid=92579 age=2s
     wait=Timeout/SysSleep

[NEXT]
  +- kbdiag session 92579
```

- **不跨身份聚合**：相同 `queryid` 若属于不同 `(dbid, userid)`，按独立画像分别展示。
- **权限与版本诚实**：非监控账号看不到他人 `queryid` 或服务端无 `sys_stat_activity.queryid`（如 KES V8R6）时，明确返回 `UNKNOWN`（退出码 `3`）与 `[REDACTED]`/`[COVERAGE]`，绝不假装“未查到”。

## 告警规则与下一步

| 现象 / 触发条件 | 级别 | 下一步 |
|---|---|---|
| `sql top` 中耗时、`temp` 或 `io` 突出 | 提示 | `kbdiag sql show --id=<queryid>` |
| `sql show` 命中正在执行的会话 PID | 提示 | `kbdiag session <pid>` |
| `track=none` 无记录或 `queryid` 被权限遮蔽 | `UNKNOWN`（退出码 `3`） | 确认 `sys_stat_statements.track` 或改用监控权限账号 |
