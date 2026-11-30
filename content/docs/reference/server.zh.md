---
title: "server：实例、参数与授权"
description: "查看实例完整版本/模式、待重启参数及授权有效期、MAC 和连接上限。"
weight: 170
aliases: ["/docs/reference/inst/", "/docs/reference/params/", "/docs/reference/license/"]
---

> 历史证据保留原始命令名、operation ID、PID 和计数；其中旧入口不是当前推荐用法。当前规范用法见第 2 节；JSON operation ID 保持兼容。没有重跑的分支不会因页面改名升级为通过。

## 1. 什么时候敲它（场景与边界）

`kbdiag server` 查看实例摘要，含完整服务端版本和 `database_mode`；`server params` 查看变更参数及 `pending_restart`；`server license` 检查授权期限、绑定 MAC 和最大连接数。它们只读当前连接到的实例，主备节点授权需分别检查。

授权到期后 KES 当前进程可能继续运行，但下一次启动可能失败；`pending_restart` 表示参数要重启后生效，不代表工具会替你重启或修改参数。

## 2. 高频用法（直接复制）

```bash
kbdiag server
kbdiag server params
kbdiag server license
kbdiag server --json
```

用全局连接参数连接目标节点。授权 MAC、路径及参数来源可能属于敏感运维信息，应按组织规则保存和分享输出。

## 3. 背后执行的 SQL 与生产影响

只读实例身份、配置来源和授权信息；不执行 `ALTER SYSTEM`、reload 或 restart。权限不足时参数来源文件/超级用户专属值可能被遮蔽，结论不会把缺失信息当作未配置。

`server` 摘要展示完整版本与模式以支持能力判断；license 每个节点独立读取本机授权文件。MAC 是授权绑定字段，不应公开传播。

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

### 历史补充：params

采集于 2026-10-07（UTC+08），本地 KingbaseES V008R006C009B0014 主节点和备节点，数据库 `test`。工具是 Go 版源码提交 `96c874f` 编译的 `~/kbdiag`（linux/amd64 静态二进制）。这是测试环境实测，不代表生产环境验收。WARN 的例子由注入脚本造出来：它用 `ALTER SYSTEM` 改了 `max_files_per_process`（需要重启的参数），reload 了配置，没有重启，所以运行值和文件里的不一样。数值只属于本次采样。

### 用法

```text
kbdiag params [--json]
```

没有自己的参数，也没有按名字过滤：看单个参数用 `ksql -c 'show x'`，或者 `--json` 配 jq。连接参数和 [`session`]({{< relref "/docs/reference/session" >}}) 相同。

### 主库，正常

```bash
~/kbdiag server params
echo EXIT_CODE=$?
```

```text
params  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:20:55+08:00)

pending restart: 0

changed: 63 parameters not at their default (sources other than default, override and this connection)
  this connection sets application_name, default_transaction_read_only, lock_timeout and statement_timeout itself, so their configured values are not shown; per-role and per-database settings show only for this role and database
  name                          setting                                                       unit  source              file
  archive_command               export TZ=Asia/Shanghai;/home/kingbase/cluster/install/ki...  -     configuration file  es_rep.conf:10
  archive_mode                  always                                                        -     configuration file  es_rep.conf:9
  control_file_copy             /home/kingbase/cluster/install/kingbase/copy_file             -     configuration file  es_rep.conf:11
  DateStyle                     ISO, MDY                                                      -     configuration file  kingbase.conf:654
  default_text_search_config    pg_catalog.english                                            -     configuration file  kingbase.conf:676
  dynamic_shared_memory_type    posix                                                         -     configuration file  kingbase.conf:140
  fsync                         on                                                            -     configuration file  es_rep.conf:23
  full_page_writes              on                                                            -     configuration file  es_rep.conf:3
  hot_standby                   on                                                            -     configuration file  es_rep.conf:13
  hot_standby_feedback          on                                                            -     configuration file  es_rep.conf:14
  lc_messages                   C                                                             -     configuration file  kingbase.conf:669
  lc_monetary                   en_US.UTF-8                                                   -     configuration file  kingbase.conf:671
  lc_numeric                    en_US.UTF-8                                                   -     configuration file  kingbase.conf:672
  lc_time                       en_US.UTF-8                                                   -     configuration file  kingbase.conf:673
  listen_addresses              *                                                             -     configuration file  es_rep.conf:1
  log_autovacuum_min_duration   0                                                             ms    configuration file  es_rep.conf:40
  log_checkpoints               on                                                            -     configuration file  es_rep.conf:38
  log_connections               on                                                            -     configuration file  es_rep.conf:32
  log_destination               stderr                                                        -     configuration file  es_rep.conf:44
  log_directory                 sys_log                                                       -     configuration file  kingbase.conf:432
  log_disconnections            on                                                            -     configuration file  es_rep.conf:33
  log_filename                  kingbase-%d.log                                               -     configuration file  es_rep.conf:43
  logging_collector             on                                                            -     configuration file  es_rep.conf:15
  log_line_prefix               %t [%p]: [%l-1] [%x] user=%u,db=%d,app=%a,client=%h           -     configuration file  es_rep.conf:42
  log_lock_waits                on                                                            -     configuration file  es_rep.conf:39
  log_min_duration_statement    1000                                                          ms    configuration file  es_rep.conf:47
  log_replication_commands      on                                                            -     configuration file  es_rep.conf:18
  log_rotation_age              1440                                                          min   configuration file  es_rep.conf:46
  log_statement                 ddl                                                           -     configuration file  es_rep.conf:36
  log_temp_files                0                                                             kB    configuration file  es_rep.conf:41
  log_timezone                  Asia/Shanghai                                                 -     configuration file  kingbase.conf:540
  log_truncate_on_rotation      on                                                            -     configuration file  es_rep.conf:45
  max_connections               100                                                           -     configuration file  es_rep.conf:7
  max_prepared_transactions     100                                                           -     configuration file  es_rep.conf:21
  max_replication_slots         32                                                            -     configuration file  es_rep.conf:12
  max_stack_depth               3072                                                          kB    configuration file  kingbase.conf:133
  max_wal_senders               32                                                            -     configuration file  es_rep.conf:5
  max_wal_size                  1024                                                          MB    configuration file  kingbase.conf:224
  min_wal_size                  80                                                            MB    configuration file  kingbase.conf:225
  ora_input_emptystr_isnull     on                                                            -     configuration file  kingbase.conf:767
  ora_integer_div_returnfloat   on                                                            -     configuration file  kingbase.conf:768
  password_encryption           scram-sha-256                                                 -     configuration file  kingbase.conf:91
  port                          54321                                                         -     configuration file  es_rep.conf:2
  primary_conninfo              user=esrep connect_timeout=10 host=192.168.105.11 port=54...  -     configuration file  kingbase.auto.conf:3
  primary_slot_name             repmgr_slot_1                                                 -     configuration file  kingbase.auto.conf:4
  shared_buffers                65536                                                         8kB   configuration file  es_rep.conf:22
  shared_preload_libraries      repmgr, synonym, plsql, force_view, kdb_flashback,plugin_...  -     configuration file  kingbase.conf:766
  synchronous_commit            remote_apply                                                  -     configuration file  es_rep.conf:20
  synchronous_standby_names     ANY 1( node2)                                                 -     configuration file  kingbase.auto.conf:7
  sys_stat_statements.track     none                                                          -     configuration file  kingbase.auto.conf:5
  tcp_keepalives_count          0                                                             -     configuration file  es_rep.conf:27
  tcp_keepalives_idle           0                                                             s     configuration file  es_rep.conf:25
  tcp_keepalives_interval       0                                                             s     configuration file  es_rep.conf:26
  tcp_user_timeout              0                                                             ms    configuration file  es_rep.conf:28
  TimeZone                      PRC                                                           -     configuration file  es_rep.conf:24
  track_real_stats              on                                                            -     configuration file  kingbase.auto.conf:6
  wal_compression               on                                                            -     configuration file  es_rep.conf:19
  wal_keep_segments             512                                                           -     configuration file  es_rep.conf:6
  wal_level                     replica                                                       -     configuration file  es_rep.conf:8
  wal_log_hints                 on                                                            -     configuration file  es_rep.conf:4
  wal_receiver_status_interval  2                                                             s     configuration file  kingbase.conf:323
  wal_receiver_timeout          30000                                                         ms    configuration file  es_rep.conf:30
  wal_sender_timeout            30000                                                         ms    configuration file  es_rep.conf:29
EXIT_CODE=0
```

- `pending restart` 列出文件里的值和正在运行的值不同的参数（服务器自己的 `pending_restart` 标志）。这里没有。
- `changed` 只列有人设过的参数：来源不是 `default`、`override`（编译或 initdb 定的）以及本连接自己的 `client`/`session`（那是 kbdiag 自己设的，列出来是噪声）。`file` 是设置它的文件和行号。
- `changed` 下面那行说明看不全的两处。kbdiag 连接时自己设了 `application_name`、`default_transaction_read_only`、`lock_timeout`、`statement_timeout`，所以它们的配置值看不到；按角色、按库的设置只看得到当前角色和库的。
- `archive_command` 这类长值会用 `...` 截断；`--json` 里是完整的。
- 备库上的列表类似，`primary_conninfo`、`primary_slot_name`、`synchronous_standby_names` 不同（kes-node2 上实采，同样是 63 个参数）。

### 没有权限时

`kbdiag_ro`（没有监控角色，走 `127.0.0.1`）：

```bash
PGPASSWORD=... ~/kbdiag --host 127.0.0.1 -U kbdiag_ro params
echo EXIT_CODE=$?
```

```text
params  UNKNOWN  (KingbaseES V008R006C009B0014, primary, kbdiag_ro@remote, 2026-10-07T17:21:08+08:00)

pending restart: 0

changed: 59 parameters not at their default (sources other than default, override and this connection)
  this connection sets application_name, default_transaction_read_only, lock_timeout and statement_timeout itself, so their configured values are not shown; per-role and per-database settings show only for this role and database
  name                          setting                                                       unit  source              file
  archive_command               export TZ=Asia/Shanghai;/home/kingbase/cluster/install/ki...  -     configuration file  ?
  archive_mode                  always                                                        -     configuration file  ?
  control_file_copy             /home/kingbase/cluster/install/kingbase/copy_file             -     configuration file  ?
  DateStyle                     ISO, MDY                                                      -     configuration file  ?
  default_text_search_config    pg_catalog.english                                            -     configuration file  ?
  dynamic_shared_memory_type    posix                                                         -     configuration file  ?
  fsync                         on                                                            -     configuration file  ?
  full_page_writes              on                                                            -     configuration file  ?
  hot_standby                   on                                                            -     configuration file  ?
  hot_standby_feedback          on                                                            -     configuration file  ?
  lc_messages                   C                                                             -     configuration file  ?
  lc_monetary                   en_US.UTF-8                                                   -     configuration file  ?
  lc_numeric                    en_US.UTF-8                                                   -     configuration file  ?
  lc_time                       en_US.UTF-8                                                   -     configuration file  ?
  listen_addresses              *                                                             -     configuration file  ?
  log_autovacuum_min_duration   0                                                             ms    configuration file  ?
  log_checkpoints               on                                                            -     configuration file  ?
  log_connections               on                                                            -     configuration file  ?
  log_destination               stderr                                                        -     configuration file  ?
  log_disconnections            on                                                            -     configuration file  ?
  logging_collector             on                                                            -     configuration file  ?
  log_line_prefix               %t [%p]: [%l-1] [%x] user=%u,db=%d,app=%a,client=%h           -     configuration file  ?
  log_lock_waits                on                                                            -     configuration file  ?
  log_min_duration_statement    1000                                                          ms    configuration file  ?
  log_replication_commands      on                                                            -     configuration file  ?
  log_rotation_age              1440                                                          min   configuration file  ?
  log_statement                 ddl                                                           -     configuration file  ?
  log_temp_files                0                                                             kB    configuration file  ?
  log_timezone                  Asia/Shanghai                                                 -     configuration file  ?
  log_truncate_on_rotation      on                                                            -     configuration file  ?
  max_connections               100                                                           -     configuration file  ?
  max_prepared_transactions     100                                                           -     configuration file  ?
  max_replication_slots         32                                                            -     configuration file  ?
  max_stack_depth               3072                                                          kB    configuration file  ?
  max_wal_senders               32                                                            -     configuration file  ?
  max_wal_size                  1024                                                          MB    configuration file  ?
  min_wal_size                  80                                                            MB    configuration file  ?
  ora_input_emptystr_isnull     on                                                            -     configuration file  ?
  ora_integer_div_returnfloat   on                                                            -     configuration file  ?
  password_encryption           scram-sha-256                                                 -     configuration file  ?
  port                          54321                                                         -     configuration file  ?
  primary_slot_name             repmgr_slot_1                                                 -     configuration file  ?
  shared_buffers                65536                                                         8kB   configuration file  ?
  synchronous_commit            remote_apply                                                  -     configuration file  ?
  synchronous_standby_names     ANY 1( node2)                                                 -     configuration file  ?
  sys_stat_statements.track     none                                                          -     configuration file  ?
  tcp_keepalives_count          3                                                             -     configuration file  ?
  tcp_keepalives_idle           2                                                             s     configuration file  ?
  tcp_keepalives_interval       2                                                             s     configuration file  ?
  tcp_user_timeout              9000                                                          ms    configuration file  ?
  TimeZone                      PRC                                                           -     configuration file  ?
  track_real_stats              on                                                            -     configuration file  ?
  wal_compression               on                                                            -     configuration file  ?
  wal_keep_segments             512                                                           -     configuration file  ?
  wal_level                     replica                                                       -     configuration file  ?
  wal_log_hints                 on                                                            -     configuration file  ?
  wal_receiver_status_interval  2                                                             s     configuration file  ?
  wal_receiver_timeout          30000                                                         ms    configuration file  ?
  wal_sender_timeout            30000                                                         ms    configuration file  ?
  only the parameters this account may read: superuser-only ones are not listed
redacted: 59 rows of params.changed hide sourcefile, sourceline (insufficient_privilege; grant sys_monitor)
EXIT_CODE=3
```

- `file` 是 `?`：这个账号看不到 `sourcefile` 和 `sourceline`，记在 `redacted` 里。
- 列表更短（59 个，不是 63 个），因为超级用户专属的参数这个账号根本看不到，最后一行说明了这点。这些参数的 `pending_restart` 也就看不到，所以没有 finding 时结论是 UNKNOWN：看不到的东西，kbdiag 不说 OK。

### 改了还没生效

```bash
~/kbdiag server params
echo EXIT_CODE=$?
```

```text
params  WARN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-07T17:21:15+08:00)

[WARN] params.pending_restart  parameter max_files_per_process was changed but the instance still runs with 1000: the new value takes effect only after a restart, the next one included
  verify: select sourcefile, sourceline, setting, applied, error from sys_file_settings where name = 'max_files_per_process'  # the value waiting in the file (needs a superuser)
  fix: ALTER SYSTEM SET max_files_per_process = '1000'  # if the change was not meant: writes the running value back; after SELECT sys_reload_conf() the flag clears (a reload clears it only when the file's value equals the running one, so ALTER SYSTEM RESET alone leaves it until a restart). Otherwise plan the restart

pending restart: 1
  name                   running  file
  max_files_per_process  1000     -

changed: 64 parameters not at their default (sources other than default, override and this connection)
  this connection sets application_name, default_transaction_read_only, lock_timeout and statement_timeout itself, so their configured values are not shown; per-role and per-database settings show only for this role and database
  name                          setting                                                       unit  source              file
  archive_command               export TZ=Asia/Shanghai;/home/kingbase/cluster/install/ki...  -     configuration file  es_rep.conf:10
  archive_mode                  always                                                        -     configuration file  es_rep.conf:9
  control_file_copy             /home/kingbase/cluster/install/kingbase/copy_file             -     configuration file  es_rep.conf:11
  DateStyle                     ISO, MDY                                                      -     configuration file  kingbase.conf:654
  default_text_search_config    pg_catalog.english                                            -     configuration file  kingbase.conf:676
  dynamic_shared_memory_type    posix                                                         -     configuration file  kingbase.conf:140
  fsync                         on                                                            -     configuration file  es_rep.conf:23
  full_page_writes              on                                                            -     configuration file  es_rep.conf:3
  hot_standby                   on                                                            -     configuration file  es_rep.conf:13
  hot_standby_feedback          on                                                            -     configuration file  es_rep.conf:14
  lc_messages                   C                                                             -     configuration file  kingbase.conf:669
  lc_monetary                   en_US.UTF-8                                                   -     configuration file  kingbase.conf:671
  lc_numeric                    en_US.UTF-8                                                   -     configuration file  kingbase.conf:672
  lc_time                       en_US.UTF-8                                                   -     configuration file  kingbase.conf:673
  listen_addresses              *                                                             -     configuration file  es_rep.conf:1
  log_autovacuum_min_duration   0                                                             ms    configuration file  es_rep.conf:40
  log_checkpoints               on                                                            -     configuration file  es_rep.conf:38
  log_connections               on                                                            -     configuration file  es_rep.conf:32
  log_destination               stderr                                                        -     configuration file  es_rep.conf:44
  log_directory                 sys_log                                                       -     configuration file  kingbase.conf:432
  log_disconnections            on                                                            -     configuration file  es_rep.conf:33
  log_filename                  kingbase-%d.log                                               -     configuration file  es_rep.conf:43
  logging_collector             on                                                            -     configuration file  es_rep.conf:15
  log_line_prefix               %t [%p]: [%l-1] [%x] user=%u,db=%d,app=%a,client=%h           -     configuration file  es_rep.conf:42
  log_lock_waits                on                                                            -     configuration file  es_rep.conf:39
  log_min_duration_statement    1000                                                          ms    configuration file  es_rep.conf:47
  log_replication_commands      on                                                            -     configuration file  es_rep.conf:18
  log_rotation_age              1440                                                          min   configuration file  es_rep.conf:46
  log_statement                 ddl                                                           -     configuration file  es_rep.conf:36
  log_temp_files                0                                                             kB    configuration file  es_rep.conf:41
  log_timezone                  Asia/Shanghai                                                 -     configuration file  kingbase.conf:540
  log_truncate_on_rotation      on                                                            -     configuration file  es_rep.conf:45
  max_connections               100                                                           -     configuration file  es_rep.conf:7
  max_files_per_process         1000                                                          -     default             -
  max_prepared_transactions     100                                                           -     configuration file  es_rep.conf:21
  max_replication_slots         32                                                            -     configuration file  es_rep.conf:12
  max_stack_depth               3072                                                          kB    configuration file  kingbase.conf:133
  max_wal_senders               32                                                            -     configuration file  es_rep.conf:5
  max_wal_size                  1024                                                          MB    configuration file  kingbase.conf:224
  min_wal_size                  80                                                            MB    configuration file  kingbase.conf:225
  ora_input_emptystr_isnull     on                                                            -     configuration file  kingbase.conf:767
  ora_integer_div_returnfloat   on                                                            -     configuration file  kingbase.conf:768
  password_encryption           scram-sha-256                                                 -     configuration file  kingbase.conf:91
  port                          54321                                                         -     configuration file  es_rep.conf:2
  primary_conninfo              user=esrep connect_timeout=10 host=192.168.105.11 port=54...  -     configuration file  kingbase.auto.conf:3
  primary_slot_name             repmgr_slot_1                                                 -     configuration file  kingbase.auto.conf:4
  shared_buffers                65536                                                         8kB   configuration file  es_rep.conf:22
  shared_preload_libraries      repmgr, synonym, plsql, force_view, kdb_flashback,plugin_...  -     configuration file  kingbase.conf:766
  synchronous_commit            remote_apply                                                  -     configuration file  es_rep.conf:20
  synchronous_standby_names     ANY 1( node2)                                                 -     configuration file  kingbase.auto.conf:7
  sys_stat_statements.track     none                                                          -     configuration file  kingbase.auto.conf:5
  tcp_keepalives_count          0                                                             -     configuration file  es_rep.conf:27
  tcp_keepalives_idle           0                                                             s     configuration file  es_rep.conf:25
  tcp_keepalives_interval       0                                                             s     configuration file  es_rep.conf:26
  tcp_user_timeout              0                                                             ms    configuration file  es_rep.conf:28
  TimeZone                      PRC                                                           -     configuration file  es_rep.conf:24
  track_real_stats              on                                                            -     configuration file  kingbase.auto.conf:6
  wal_compression               on                                                            -     configuration file  es_rep.conf:19
  wal_keep_segments             512                                                           -     configuration file  es_rep.conf:6
  wal_level                     replica                                                       -     configuration file  es_rep.conf:8
  wal_log_hints                 on                                                            -     configuration file  es_rep.conf:4
  wal_receiver_status_interval  2                                                             s     configuration file  kingbase.conf:323
  wal_receiver_timeout          30000                                                         ms    configuration file  es_rep.conf:30
  wal_sender_timeout            30000                                                         ms    configuration file  es_rep.conf:29
EXIT_CODE=1
```

- `params.pending_restart` 是 WARN，每个参数一条，线就是服务器自己的 `pending_restart` 标志。现在业务没受影响：实例还在跑旧值。但下一次重启（包括故障切换后的重启）会突然换成新值。
- `pending restart` 里显示的是运行值；文件里等着的值这里显示 `-`。`verify` 给了一条查询（`sys_file_settings`，需要超级用户）。
- `fix` 是把运行值写回去：`ALTER SYSTEM SET x = '<运行值>'`，再 `SELECT sys_reload_conf()`。PostgreSQL 12 的 reload 只在文件里的值等于运行值时才清掉 pending 标志，只做 `ALTER SYSTEM RESET` 会一直挂到下次重启。如果这个改动是有意的，就该去安排重启。
- `max_files_per_process` 在 `changed` 里来源是 `default`：等着重启的参数不管来源都会列出，因为改了之后它的来源仍然读成 `default`。
- 配置文件有错（`sys_file_settings.error`）这一项没做：`kbdiag_ro` 读不了那个视图。

### 退出码

| 退出码 | 含义 |
|---|---|
| 0 | OK |
| 1 | WARN：有参数改了要重启才生效 |
| 3 | UNKNOWN：有数据没采到或看不到 |
| 64 | 参数错误 |
| 69 | 连不上数据库 |

[返回使用手册]({{< relref "/docs/reference" >}})

### 历史补充：license

采集于 2026-10-23（UTC+08），本地 KingbaseES V008R006C009B0014 主节点和备节点，数据库 `test`。工具是 Go 版源码提交 `5efa1fc` 编译的 `~/kbdiag`（linux/amd64 静态二进制）。这是测试环境实测，不代表生产环境验收。没有注入故障。两台实验机都是永久授权，所以下面的实采结果都是 OK；WARN 和 FAIL 的例子取自单元测试的夹具，不是实采（见下文）。数值只属于本次采样。

### 用法

```text
kbdiag license [--json]
```

| 参数 | 作用 |
|---|---|
| `--json` | 输出 JSON |

连接参数和 [`session`]({{< relref "/docs/reference/session" >}}) 相同。没有阈值参数：30 天这条线是服务器自己定的。

### 为什么要这条命令

KES 只在实例启动时校验授权。授权到期不会让正在运行的实例停下，查询照常，问题要到下次重启才暴露：启动报 `license file expired`，起不来。计划内的维护重启或故障切换，正是最不想碰上这件事的时候。`license` 用 `get_license_validdays()` 读出剩余天数，日常巡检就能提前发现。

### 主库

```bash
~/kbdiag server license
echo EXIT_CODE=$?
```

```text
license  OK  (KingbaseES V008R006C009B0014, primary, system@local, 2026-10-23T13:57:00+08:00)

license
  left             permanent
  file             /home/kingbase/cluster/install/kingbase/bin/../../license.dat
  product          KingbaseES V8
  edition          SALES-企业版 V8R6
  version          V008R006C
  produced on      2021-10-13
  validity         0
  floating base    off (counts from the production date)
  mac              00:00:00:00:00:00
  max connections  0
  KES checks the license only when the instance starts
EXIT_CODE=0
```

- `left` 来自 `get_license_validdays()`：`-2` 是永久授权（`permanent`），其他负数表示已过期，否则是剩余天数。
- 其余各行来自 `get_license_info()`：`file` 是实例加载的授权文件，然后依次是产品名、细分版本模板、版本号、生产日期、有效期间、有效期从生产日期算还是从加载那天算（`floating base`）、绑定的 MAC 地址、最大连接数。授权里标为禁用的字段显示 `-`。
- `validity 0`、全零的 MAC 和 `max connections 0` 按 KES 返回的原样展示。这里的 `0` 是什么意思没有文档说明；这份永久授权三项都是 0。
- 授权里的用户名称、项目名称和序列号不展示：诊断用不到，又是客户信息。文件路径照样展示，因为要知道实例读的是哪份 `license.dat`；路径里可能带客户的目录名，把输出贴到别处时注意。

### 备库

```bash
~/kbdiag server license
echo EXIT_CODE=$?
```

```text
license  OK  (KingbaseES V008R006C009B0014, standby, system@local, 2026-10-23T13:57:29+08:00)

license
  left             permanent
  file             /home/kingbase/cluster/install/kingbase/bin/../../license.dat
  product          KingbaseES V8
  edition          SALES-企业版 V8R6
  version          V008R006C
  produced on      2021-10-13
  validity         0
  floating base    off (counts from the production date)
  mac              00:00:00:00:00:00
  max connections  0
  KES checks the license only when the instance starts
EXIT_CODE=0
```

备库按同样的规则判。每个节点各有一份 `license.dat`，备库升主以后也要靠自己的授权才能再启动，所以每个节点都要跑 `license`。

### 没有权限时

`kbdiag_ro`（没有监控角色，走 `127.0.0.1`）：

```bash
PGPASSWORD=... ~/kbdiag --host 127.0.0.1 -U kbdiag_ro license
echo EXIT_CODE=$?
```

除了首行是 `kbdiag_ro@remote`，输出和上面主库的完全相同，退出码 0；备库上也一样。两个函数 PUBLIC 都能执行，不需要授予任何角色。

### JSON

```bash
~/kbdiag --json license
```

```json
{
  "command": "license",
  "verdict": "OK",
  "context": {
    "version": "KingbaseES V008R006C009B0014",
    "role": "primary",
    "location": "local",
    "user": "system",
    "database": "test",
    "collected_at": "2026-10-23T13:57:30+08:00"
  },
  "data": {
    "license.info": {
      "status": "ok",
      "reason": null,
      "columns": [
        "valid_days",
        "file",
        "product",
        "edition",
        "product_version",
        "produced_on",
        "validity_period",
        "floating_base",
        "mac",
        "max_connections"
      ],
      "rows": [
        [
          -2,
          "/home/kingbase/cluster/install/kingbase/bin/../../license.dat",
          "KingbaseES V8",
          "SALES-企业版 V8R6",
          "V008R006C",
          "2021-10-13",
          "0",
          false,
          "00:00:00:00:00:00",
          "0"
        ]
      ],
      "truncated": 0
    }
  },
  "findings": [],
  "redacted": []
}
```

`valid_days` 保留原始数值（这里是 `-2`）。定时巡检只看退出码就够了：1 表示该续了，2 表示下次重启前必须换好。

### 快到期和已到期

取自单元测试的夹具（`license_expiring` 和 `license_expired`），不是实采：两台实验机都是永久授权，快到期的授权要找厂商出。判定本身只是一次整数比较，单元测试覆盖了边界（`-2`、`-1`、`0`、`1`、`30`、`31`、极值、NULL）。

```text
license  WARN  (KingbaseES V008R006C009B0014, primary, system@local, 2026-09-27T21:20:09+08:00)

[WARN] license.expiring  the license expires in 12 days: the instance keeps running, but after that it will not start again
  fix: SELECT sys_reload_license('<new license.dat>')  # ask the vendor's sales for a new license now, then load it; or sys_ctl reload_license <file> (V8R6) / sys_ctl -D <data> reload_license -L <file> (V9); the KES FAQ says no restart is needed, not tried by kbdiag: check with the verify step
  verify: SELECT get_license_validdays()  # after the new license.dat is in place: -2 is permanent, else the days left

license
  left             12 days
  ...
```

```text
license  FAIL  (KingbaseES V008R006C009B0014, standby, system@local, 2026-09-27T21:20:09+08:00)

[FAIL] license.expired  the license has expired: the instance keeps running, but it will not start again after a restart
  fix: SELECT sys_reload_license('<new license.dat>')  # do not restart this instance before the new license is loaded; the license itself comes from the vendor's sales; or sys_ctl reload_license <file> (V8R6) / sys_ctl -D <data> reload_license -L <file> (V9); the KES FAQ says no restart is needed, not tried by kbdiag: check with the verify step
  verify: SELECT get_license_validdays()  # after the new license.dat is in place: -2 is permanent, else the days left

license
  left             expired (-1)
  ...
```

- `license.expiring`（WARN）：剩 0 到 30 天。线是服务器自己的：到期前 30 天，KES 在登录时提示 `License file will expire in 30 days`。
- `license.expired`（FAIL）：`-2` 以外的任何负数。KES 社区说明 `-1` 表示已过期，也有人报告过其他负数；kbdiag 把不认识的负数当成过期，不报 OK。实例还在跑，但下次启动注定失败，所以是 FAIL。
- `get_license_validdays()` 返回 NULL 时，`left` 一行写明原因，结论是 UNKNOWN。
- fix 用 `sys_reload_license()` 加载新授权，V8R6 和 V9 都有这个函数。`sys_ctl` 的写法分版本（V8R6C9 的 `--help` 是 `sys_ctl reload_license LICENSE_FILE`，V9 FAQ 是 `sys_ctl -D … reload_license -L …`），两种都写进了说明。KES FAQ 说不用重启；实验环境没试过，换完用 `verify` 的查询核对。kbdiag 自己从不加载授权：它是只读的，授权也由厂商出，不是数据库能修的。

### 退出码

| 退出码 | 含义 |
|---|---|
| 0 | OK |
| 1 | WARN：授权 30 天内到期 |
| 2 | FAIL：授权已到期，实例再启动就起不来 |
| 3 | UNKNOWN：有数据没采到或看不到 |
| 64 | 参数错误 |
| 69 | 连不上数据库 |

[返回使用手册]({{< relref "/docs/reference" >}})

## 5. 看到异常下一步做什么

| 信号 | 下一步 |
|---|---|
| 参数 pending_restart | 核对参数来源与变更计划，在批准窗口安排重启 |
| 授权即将到期/已过期 | 联系授权管理员核验文件和节点；不要直接复制其他节点授权 |
| MAC 不匹配或连接上限异常 | 核对节点网卡绑定和授权连接额度，联系供应商/管理员 |
| 版本/模式与预期不同 | 核对连接目标，比较完整版本和 `database_mode` |
