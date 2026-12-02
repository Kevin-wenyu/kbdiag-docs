---
title: "server: instance, parameters and license"
description: "Inspect full server version/mode, pending_restart parameters and license validity, MAC and connection limit."
weight: 170
aliases: ["/docs/reference/inst/", "/docs/reference/params/", "/docs/reference/license/"]
---

> Historical evidence retains original command names, operation IDs, PIDs and counters. Old routes inside captures are not current recipes; use section 2. JSON operation IDs remain compatible. Renaming a page does not upgrade untested branches to passed.

## 1. When to run (scope & boundaries)

`kbdiag server` shows the instance summary, including full server version and `database_mode`. `server params` lists changed settings and `pending_restart`; `server license` checks validity, bound MAC and maximum connections. These commands inspect the connected instance only; check primary and standby licenses separately.

KES may keep the current process running after license expiry, while the next startup can fail. `pending_restart` means a setting requires restart; kbdiag does not change parameters or restart the server.

## 2. Common recipes

```bash
kbdiag server
kbdiag server params
kbdiag server license
kbdiag server --json
```

Use global connection flags to reach the intended node. License MAC/path and parameter sources can be sensitive operational data; store and share output under your organization's rules.

## 3. SQL executed & production impact

Reads instance identity, configuration sources and license information; it does not run `ALTER SYSTEM`, reload or restart. Privileges may hide source files or superuser-only settings, and missing information is not treated as unset.

The summary exposes full version and mode for capability awareness. Each node reads its own license file. The MAC is a license-binding field and should not be shared publicly.

## 4. Reading the output & dual-version validation matrix

Confirm full version, role and mode first. `pending_restart=true` means the running server has not adopted a setting requiring restart; review its source and plan a maintenance window. License days: expired is FAIL, within 30 days is WARN, and a permanent license is shown as `permanent`. MAC and connection limit help verify binding and capacity.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; Merged-binary inst/identity OK/0; previous params/license smoke and S7 permission checks retained. Pending restart and expired-license branches not injected. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Previous inst/params/license smoke retained; no new restart or license fault injection on standby. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; Merged-binary inst/identity OK/0; previous params/license smoke and S7 permission checks retained. Pending restart and expired-license branches not injected. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Previous inst/params/license smoke retained; no new restart or license fault injection on standby. |


### 4.1 Real output examples and evidence scope

Sources are clean captures under local `/tmp/kbdiag-live-examples/v8/` and `v9/`, cross-checked with JSON and exit codes. Integrated code baseline: `ca116f2` (contains `a5ecce8` and `8ffcefb`). Excerpts select relevant sections; values are not invented and untested fault branches are not marked passed.

**V8 live excerpt** — `v8/polish-inst.txt`, code `ca116f2`.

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

**V9 live excerpt** — `v9/polish-inst.txt`, code `ca116f2`.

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

The lab used 2c4g VMs and four paced clients for 28 seconds. No disk filling, connection saturation, large lock storm, long soak, live wraparound or expiry fault was attempted. These paths remain not_run or L1/L2_only; system-account injection does not replace the separate S7 permission matrix.

### Historical supplement: params

Captured on 2026-10-07 (UTC+08) on a local KingbaseES V008R006C009B0014 primary and standby, database `test`, using `~/kbdiag` built from Go source commit `96c874f` (static linux/amd64 binary). This is lab evidence, not production validation. The WARN example was created by an injection script: it changed `max_files_per_process` (a parameter that needs a restart) with `ALTER SYSTEM`, reloaded the configuration, and did not restart, so the running value differs from the file. Values belong to this capture only.

### Usage

```text
kbdiag params [--json]
```

No options of its own, and no pattern argument: to see one parameter use `ksql -c 'show x'`, or `--json` with jq. Connection options are the same as for [`session`]({{< relref "/docs/reference/session" >}}).

### Healthy primary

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

- `pending restart` lists the parameters whose file value differs from what is running (the server's own `pending_restart` flag). None here.
- `changed` lists only what someone set: sources other than `default`, `override` (fixed at compile or initdb time) and this connection's own `client`/`session` (those are kbdiag's own settings and would be noise). `file` is the file and line that set it.
- The line under `changed` names the two limits of what can be seen. kbdiag sets `application_name`, `default_transaction_read_only`, `lock_timeout` and `statement_timeout` itself on its connection, so their configured values are not shown. Per-role and per-database settings show only for this role and database.
- Long values such as `archive_command` are cut with `...`; `--json` has them in full.
- The standby shows a similar list, with `primary_conninfo`, `primary_slot_name` and `synchronous_standby_names` differing (captured on kes-node2; 63 parameters changed there too).

### Without privileges

`kbdiag_ro` (no monitoring role, over `127.0.0.1`):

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

- `file` is `?`: this account cannot see `sourcefile` and `sourceline`. They are recorded under `redacted`.
- The list is shorter (59 instead of 63) because superuser-only parameters are not visible to this account at all, and the text says so on its last line. Their `pending_restart` flag is invisible too, so with no finding the verdict is UNKNOWN: kbdiag will not say OK about something it cannot see.

### A change waiting for a restart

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

- `params.pending_restart` is a WARN, one per parameter. The line is the server's own `pending_restart` flag. The business is not affected now: the instance still runs the old value. But the next restart, including one after a failover, will suddenly switch to the new value.
- `pending restart` shows the running value; the value waiting in the file is shown as `-` here. The `verify` line gives a query for it (`sys_file_settings`; it needs a superuser).
- The `fix` line writes the running value back with `ALTER SYSTEM SET x = '<running value>'` and then `SELECT sys_reload_conf()`. In PostgreSQL 12 a reload clears the pending flag only when the file's value equals the running value, so `ALTER SYSTEM RESET` alone would leave the flag until the next restart. If the change was meant, plan the restart instead.
- `max_files_per_process` is listed in `changed` with source `default`: a parameter that waits for a restart is listed whatever its source, because after the change its source still reads `default`.
- Config file errors (`sys_file_settings.error`) are not checked: `kbdiag_ro` cannot read that view.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | OK |
| 1 | WARN: a parameter change waits for a restart |
| 3 | UNKNOWN: data not collected or not visible |
| 64 | Usage error |
| 69 | Cannot connect |

[Back to the manual]({{< relref "/docs/reference" >}})

### Historical supplement: license

Captured on 2026-10-23 (UTC+08) on a local KingbaseES V008R006C009B0014 primary and standby, database `test`, using `~/kbdiag` built from Go source commit `5efa1fc` (static linux/amd64 binary). This is lab evidence, not production validation. No fault was injected. Both lab nodes have a permanent license, so the captures below are all OK; the WARN and FAIL examples are taken from the unit-test fixtures, not captured (see below). Values belong to this capture only.

### Usage

```text
kbdiag license [--json]
```

| Option | Effect |
|---|---|
| `--json` | Print JSON |

Connection options are the same as for [`session`]({{< relref "/docs/reference/session" >}}). There is no threshold option: the 30-day line is the server's own.

### Why this command

KES checks the license only when the instance starts. An expired license does not stop a running instance: queries go on as usual, and the problem shows only at the next restart, which fails with `license file expired`. A planned maintenance restart or a failover is the worst moment to find out. `license` reads the days left with `get_license_validdays()` so that a routine check catches it before then.

### Primary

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

- `left` comes from `get_license_validdays()`: `-2` is a permanent license (`permanent`), any other negative number means expired, otherwise it is the days left.
- The other lines come from `get_license_info()`: `file` is the license file the instance loaded, then the product, edition template, version, production date, validity period, whether the period counts from the production date or from the day the license was loaded (`floating base`), the bound MAC address and the connection limit. A field the license marks as disabled is shown as `-`.
- `validity 0`, an all-zero MAC and `max connections 0` are shown as KES reports them. What `0` means there is not documented; this permanent license has all three.
- The user name, project name and serial number in the license are not shown: diagnosis does not need them, and they are the customer's information. The file path is shown, because you need to know which `license.dat` the instance reads; it can contain a customer's directory name, so keep that in mind when you paste the output elsewhere.

### Standby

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

The standby is judged the same way. Each node has its own `license.dat`, and a standby that is promoted needs its own valid license to start again, so run `license` on every node.

### Without privileges

`kbdiag_ro` (no monitoring role, over `127.0.0.1`):

```bash
PGPASSWORD=... ~/kbdiag --host 127.0.0.1 -U kbdiag_ro license
echo EXIT_CODE=$?
```

The output was identical to the primary's above, apart from `kbdiag_ro@remote` in the first line, and the exit code was 0; the same on the standby. Both functions are executable by PUBLIC, so no role is needed.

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

`valid_days` keeps the raw number (`-2` here). For a scheduled check, the exit code alone is enough: 1 means renew soon, 2 means renew before the next restart.

### Expiring and expired

Taken from the unit-test fixtures (`license_expiring` and `license_expired`), not captured: both lab nodes have a permanent license, and a license that is about to expire has to come from the vendor. The rule itself is one integer comparison, covered by unit tests at the edges (`-2`, `-1`, `0`, `1`, `30`, `31`, extreme values, NULL).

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

- `license.expiring` (WARN): 0 to 30 days left. The line is the server's own: 30 days before expiry, KES warns at login with `License file will expire in 30 days`.
- `license.expired` (FAIL): any negative number other than `-2`. The KES community documents `-1` as expired; other negative numbers have been reported too, and kbdiag treats an unknown negative number as expired rather than calling it OK. The instance is still running, but it is certain to fail at the next start, so this is a FAIL.
- If `get_license_validdays()` returns NULL, `left` says so and the verdict is UNKNOWN.
- The fix loads a new license with `sys_reload_license()`, which exists on both V8R6 and V9. The `sys_ctl` form differs between versions (V8R6C9's `--help` shows `sys_ctl reload_license LICENSE_FILE`; the V9 FAQ shows `sys_ctl -D … reload_license -L …`), so both are in the note. The KES FAQ says no restart is needed; this has not been tried in the lab, so check with the `verify` query afterwards. kbdiag itself never loads a license: it is read-only, and the license comes from the vendor, not from the database.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | OK |
| 1 | WARN: the license expires within 30 days |
| 2 | FAIL: the license has expired; the instance will not start again |
| 3 | UNKNOWN: data not collected or not visible |
| 64 | Usage error |
| 69 | Cannot connect |

[Back to the manual]({{< relref "/docs/reference" >}})

## 5. What to do next

| Signal | Next step |
|---|---|
| Parameter is pending restart | Verify source and change plan; schedule restart in an approved window |
| License is near expiry/expired | Ask the license administrator to verify the file and node; do not copy another node's license blindly |
| MAC mismatch or unexpected connection limit | Verify node binding and licensed connection quota with the vendor/admin |
| Version/mode differs from expectation | Verify the connection target and compare full version and `database_mode` |
