---
title: "CLI reference"
linkTitle: "CLI reference"
description: "Auto-generated command, subcommand, and flag reference for all 18 canonical kbdiag commands."
weight: 45
---

> Auto-generated from `cli-manifest.json` covering all **18** canonical top-level commands (7 groups), visible subcommands, and flags. Do not edit manually.

## Global flags

All commands inherit these connection and budget flags (precedence: explicit CLI flag > `KINGBASE_*` > `PG*` > default; `--help` is available on all commands, while `--version` is root-only via `kbdiag --version`):

| Flag | Short | Default | Description |
|---|---|---|---|
| `--dbname` | `-d` | `test` | database to connect to |
| `--debug` | — | `false` | log probe SQL templates, timings and row counts to stderr |
| `--host` | `-h` | — | server host, or socket directory (default /tmp) |
| `--json` | — | `false` | print the report as JSON |
| `--password` | `-W` | `false` | prompt for a password without echo |
| `--port` | `-p` | `54321` | server port |
| `--sslmode` | — | — | SSL mode (PGSSLMODE environment; default prefer) |
| `--timeout` | — | `10s` | statement timeout for each query |
| `--total-timeout` | — | `30s` | overall deadline for the whole command |
| `--user` | `-U` | `system` | database user (KINGBASE_* environment overrides PG*; password from -W, KINGBASE_PASSWORD, PGPASSWORD or ~/.pgpass) |

## Entry {#group-0}

### `status`

- Usage: `kbdiag status` · Field guide: [`status`]({{< relref "/docs/reference/status" >}})
- Summary: Show what this instance is and whether its basics hold: role, replication, connections, sizes, disk [both]

## Runtime & Concurrency {#group-1}

### `session` (aliases: `sessions`)

- Usage: `kbdiag session [pid]` · Field guide: [`session`]({{< relref "/docs/reference/session" >}})
- Summary: List sessions or inspect one PID; wait summary [triage]

| Route | Aliases | Summary |
|---|---|---|
| `kbdiag session waits` | — | Summarize what sessions are waiting on right now |

| Command path | Local flag | Default | Description |
|---|---|---|---|
| `kbdiag session` | `--all` | `false` | text-only: list every session, including idle ones and background processes |
| `kbdiag session` | `--app` | — | text-only: filter displayed sessions by exact application_name |
| `kbdiag session` | `--idle-in-txn-warn` | `300` | seconds idle in transaction before WARN |
| `kbdiag session` | `--limit` | `50` | max rows to show, 0 for all (findings still cover every row) |
| `kbdiag session` | `--lock-wait-warn` | `10` | seconds waiting for a lock before WARN |
| `kbdiag session` | `--min-xact-age` | `0` | text-only: filter displayed sessions with transaction age >= N seconds |
| `kbdiag session` | `--session-db` | — | text-only: filter displayed sessions by database name (summary/findings/JSON remain unfiltered) |
| `kbdiag session` | `--session-user` | — | text-only: filter displayed sessions by database user (summary/findings/JSON remain unfiltered) |
| `kbdiag session` | `--sort` | `xact` | text-only: sort displayed sessions by xact (transaction age) or query (current/last statement start age) |
| `kbdiag session` | `--sql-len` | `-1` | text-only: max SQL width (default auto-fits terminal width; 0 for unlimited, bounded by track_activity_query_size) |
| `kbdiag session` | `--state` | — | text-only: filter displayed sessions: active, idle, idle-in-txn, waiting (any non-idle wait event) |
| `kbdiag session` | `--wait-type` | — | text-only: filter displayed sessions by wait_event_type (e.g. Lock, IO, LWLock) |
| `kbdiag session` | `--wide` | `false` | text-only: show client:port, backend age, and queryid columns |

### `lock` (aliases: `locks`)

- Usage: `kbdiag lock [pid]` · Field guide: [`lock`]({{< relref "/docs/reference/lock" >}})
- Summary: List lock waits and their direct blockers [triage]

| Command path | Local flag | Default | Description |
|---|---|---|---|
| `kbdiag lock` | `--limit` | `50` | max rows to show, 0 for all (findings still cover every row) |
| `kbdiag lock` | `--lock-wait-warn` | `10` | seconds waiting for a lock before WARN |
| `kbdiag lock` | `--table` | — | filter locks by relation name |
| `kbdiag lock` | `--tree` | `false` | show blocking tree and queued predecessors |

### `txn`

- Usage: `kbdiag txn` · Field guide: [`txn`]({{< relref "/docs/reference/txn" >}})
- Summary: List open transactions and prepared (2PC) ones, or drill down by --xid/--gid [triage]

| Command path | Local flag | Default | Description |
|---|---|---|---|
| `kbdiag txn` | `--gid` | — | drill down into one prepared (2PC) transaction by exact GID |
| `kbdiag txn` | `--limit` | `50` | max rows to show, 0 for all (findings still cover every row) |
| `kbdiag txn` | `--prepared-warn` | `900` | prepared transaction age in seconds before WARN |
| `kbdiag txn` | `--xact-warn` | `300` | transaction age in seconds before WARN |
| `kbdiag txn` | `--xid` | — | drill down into a transaction or horizon reference by positive uint64 XID |

### `progress`

- Usage: `kbdiag progress` · Field guide: [`progress`]({{< relref "/docs/reference/progress" >}})
- Summary: How far running VACUUM, CREATE INDEX, CLUSTER / VACUUM FULL and CHECKPOINT have got [triage]

## Workload {#group-2}

### `sql`

- Usage: `kbdiag sql` · Field guide: [`sql`]({{< relref "/docs/reference/sql" >}})
- Summary: Cumulative SQL statistics; defaults to top [both]

| Route | Aliases | Summary |
|---|---|---|
| `kbdiag sql top` | — | Cumulative top SQL from sys_stat_statements; says so when statements are not being collected |
| `kbdiag sql show [signed-int64]` | — | Inspect cumulative SQL profile by signed queryid |

| Command path | Local flag | Default | Description |
|---|---|---|---|
| `kbdiag sql` | `--by` | `time` | order: time (total), mean, calls, io (blocks read), temp (temp blocks written) |
| `kbdiag sql` | `--limit` | `20` | max rows to show, 0 for all (findings still cover every row) |
| `kbdiag sql` | `--sql-db` | — | filter statement statistics by database name |
| `kbdiag sql` | `--sql-user` | — | filter statement statistics by user name |
| `kbdiag sql top` | `--by` | `time` | order: time (total), mean, calls, io (blocks read), temp (temp blocks written) |
| `kbdiag sql top` | `--limit` | `20` | max rows to show, 0 for all (findings still cover every row) |
| `kbdiag sql top` | `--sql-db` | — | filter statement statistics by database name |
| `kbdiag sql top` | `--sql-user` | — | filter statement statistics by user name |
| `kbdiag sql show` | `--id` | — | signed decimal int64 query ID (including 0) |
| `kbdiag sql show` | `--sql-db` | — | filter by statement database |
| `kbdiag sql show` | `--sql-user` | — | filter by statement user |

### `profile`

- Usage: `kbdiag profile` · Field guide: [`profile`]({{< relref "/docs/reference/profile" >}})
- Summary: Sample bounded 1s deltas of database counters, WAL rate, and wait events [triage]

| Command path | Local flag | Default | Description |
|---|---|---|---|
| `kbdiag profile` | `--duration` | `10s` | sampling window length between 1s and 60s |

## Storage & Objects {#group-3}

### `space`

- Usage: `kbdiag space` · Field guide: [`space`]({{< relref "/docs/reference/space" >}})
- Summary: Show where the space goes: filesystems, WAL, databases, tablespaces [both]

### `object` (aliases: `obj`)

- Usage: `kbdiag object` · Field guide: [`object`]({{< relref "/docs/reference/object" >}})
- Summary: Inventory and diagnose database objects [both]

| Route | Aliases | Summary |
|---|---|---|
| `kbdiag object summary` | — | Inventory object counts and sizes by schema |
| `kbdiag object table [name]` | `tables` | Rank tables or inspect a single table |
| `kbdiag object index [name]` | `indexes` | Rank indexes or inspect a single index |
| `kbdiag object seq [name]` | — | Check sequence capacity and exhaustion risk |

| Command path | Local flag | Default | Description |
|---|---|---|---|
| `kbdiag object` | `--all-schemas` | `false` | include all schemas |
| `kbdiag object` | `--exact` | `false` | compute exact bytes within bounded budget |
| `kbdiag object` | `--exact-budget` | `20` | maximum objects for exact sizes |
| `kbdiag object` | `--schema` | `[]` | include schema (repeatable) |
| `kbdiag object summary` | `--all-schemas` | `false` | include all schemas |
| `kbdiag object summary` | `--exact` | `false` | compute exact sizes |
| `kbdiag object summary` | `--exact-budget` | `20` | exact-size budget |
| `kbdiag object summary` | `--schema` | `[]` | include schema (repeatable) |
| `kbdiag object table` | `--all-schemas` | `false` | include all schemas |
| `kbdiag object table` | `--by` | `size` | order by size, rows, dead or seq_scan |
| `kbdiag object table` | `--exact` | `false` | compute exact sizes |
| `kbdiag object table` | `--exact-budget` | `20` | exact-size budget |
| `kbdiag object table` | `--limit` | `20` | rows to display |
| `kbdiag object table` | `--partitioned` | `false` | show partition parents and leaves |
| `kbdiag object table` | `--schema` | `[]` | include schema (repeatable) |
| `kbdiag object index` | `--all-schemas` | `false` | include all schemas |
| `kbdiag object index` | `--by` | `size` | order by size or scans |
| `kbdiag object index` | `--exact` | `false` | compute exact sizes |
| `kbdiag object index` | `--exact-budget` | `20` | exact-size budget |
| `kbdiag object index` | `--invalid` | `false` | show invalid/not-ready indexes |
| `kbdiag object index` | `--limit` | `20` | rows to display |
| `kbdiag object index` | `--schema` | `[]` | include schema (repeatable) |
| `kbdiag object index` | `--unused` | `false` | show zero-scan indexes (review only) |
| `kbdiag object seq` | `--all-schemas` | `false` | include all schemas |
| `kbdiag object seq` | `--limit` | `20` | rows to display |
| `kbdiag object seq` | `--schema` | `[]` | include schema (repeatable) |

### `vacuum`

- Usage: `kbdiag vacuum` · Field guide: [`vacuum`]({{< relref "/docs/reference/vacuum" >}})
- Summary: Which tables have the most dead tuples, whether autovacuum will clean them, and what is vacuuming now [triage]

| Command path | Local flag | Default | Description |
|---|---|---|---|
| `kbdiag vacuum` | `--all-schemas` | `false` | include all schemas |
| `kbdiag vacuum` | `--limit` | `20` | max rows to show, 0 for all (findings still cover every row) |
| `kbdiag vacuum` | `--schema` | `[]` | filter table schemas (repeatable) |

### `freeze`

- Usage: `kbdiag freeze` · Field guide: [`freeze`]({{< relref "/docs/reference/freeze" >}})
- Summary: How far each database is from transaction ID wraparound; the oldest tables of this one [both]

| Command path | Local flag | Default | Description |
|---|---|---|---|
| `kbdiag freeze` | `--all-schemas` | `false` | include all schemas |
| `kbdiag freeze` | `--limit` | `20` | max rows to show, 0 for all (findings still cover every row) |
| `kbdiag freeze` | `--schema` | `[]` | filter table schemas (repeatable) |

## Durability & Flush {#group-4}

### `wal`

- Usage: `kbdiag wal` · Field guide: [`wal`]({{< relref "/docs/reference/wal" >}})
- Summary: Where WAL is, how much sys_wal holds, and what keeps it: settings, slots, archiving [triage]

| Route | Aliases | Summary |
|---|---|---|
| `kbdiag wal archive` | — | Whether WAL archiving works: settings, last success and failure, WAL waiting to be archived |

### `checkpoint`

- Usage: `kbdiag checkpoint` · Field guide: [`checkpoint`]({{< relref "/docs/reference/checkpoint" >}})
- Summary: The last checkpoint, timed vs requested checkpoints, who writes dirty buffers, and the settings [both]

## Replication & Server {#group-5}

### `repl`

- Usage: `kbdiag repl` · Field guide: [`repl`]({{< relref "/docs/reference/repl" >}})
- Summary: Replication from this node's side: each standby's lag and the synchronous settings on a primary; receive and replay on a standby [triage]

### `slots`

- Usage: `kbdiag slots [name]` · Field guide: [`slots`]({{< relref "/docs/reference/slots" >}})
- Summary: List replication slots or inspect one slot in detail; flag inactive or WAL-lost ones [triage]

### `cluster`

- Usage: `kbdiag cluster` · Field guide: [`cluster`]({{< relref "/docs/reference/cluster" >}})
- Summary: repmgr's view of the cluster (nodes, roles, upstreams, latest events), checked against this node; connects to database esrep unless -d is given [triage]

| Command path | Local flag | Default | Description |
|---|---|---|---|
| `kbdiag cluster` | `--events-limit` | `5` | maximum collected historical events to display (0 shows all collected events) |

### `server`

- Usage: `kbdiag server` · Field guide: [`server`]({{< relref "/docs/reference/server" >}})
- Summary: Instance configuration and license [inventory]

| Route | Aliases | Summary |
|---|---|---|
| `kbdiag server params` | — | Which parameters are not at their default and where they are set; flag changes waiting for a restart |
| `kbdiag server license` | — | Days the license has left and what it says; WARN within 30 days, FAIL once expired (the next start fails) |

## Health Check {#group-6}

### `check`

- Usage: `kbdiag check` · Field guide: [`check`]({{< relref "/docs/reference/check" >}})
- Summary: Bounded health check: fatal findings first, with explicit domain coverage [both]

| Command path | Local flag | Default | Description |
|---|---|---|---|
| `kbdiag check` | `--html` | — | write an offline static HTML report |
| `kbdiag check` | `--html-raw-sql` | `false` | include raw SQL in HTML report |
