---
title: "Command reference"
description: "18 commands organized into seven operational groups."
weight: 10
---

`kbdiag` provides **18** top-level commands grouped by operational workflow (matching `kbdiag --help`). Legacy command paths remain supported as hidden aliases without changing JSON compatibility. See [CLI reference]({{< relref "/docs/cli-reference" >}}) for the auto-generated full flag list.

<!-- GENERATED:CLI-GROUPS-EN:START -->
## Entry {#group-0}

| Command | Routes and summary |
|---|---|
| [`status`]({{< relref "/docs/reference/status" >}}) | Show what this instance is and whether its basics hold: role, replication, connections, sizes, disk |

## Runtime & Concurrency {#group-1}

| Command | Routes and summary |
|---|---|
| [`session`]({{< relref "/docs/reference/session" >}}) | `session waits` — List sessions or inspect one PID; wait summary |
| [`lock`]({{< relref "/docs/reference/lock" >}}) | List lock waits and their direct blockers |
| [`txn`]({{< relref "/docs/reference/txn" >}}) | List open transactions and prepared (2PC) ones, or drill down by --xid/--gid |
| [`progress`]({{< relref "/docs/reference/progress" >}}) | How far running VACUUM, CREATE INDEX, CLUSTER / VACUUM FULL and CHECKPOINT have got |

## Workload {#group-2}

| Command | Routes and summary |
|---|---|
| [`sql`]({{< relref "/docs/reference/sql" >}}) | `sql top`; `sql show [signed-int64]` — Cumulative SQL statistics; defaults to top |
| [`profile`]({{< relref "/docs/reference/profile" >}}) | Sample bounded 1s deltas of database counters, WAL rate, and wait events |

## Storage & Objects {#group-3}

| Command | Routes and summary |
|---|---|
| [`space`]({{< relref "/docs/reference/space" >}}) | Show where the space goes: filesystems, WAL, databases, tablespaces |
| [`object`]({{< relref "/docs/reference/object" >}}) | `object summary`; `object table [name]`; `object index [name]`; `object seq [name]` — Inventory and diagnose database objects |
| [`vacuum`]({{< relref "/docs/reference/vacuum" >}}) | Which tables have the most dead tuples, whether autovacuum will clean them, and what is vacuuming now |
| [`freeze`]({{< relref "/docs/reference/freeze" >}}) | How far each database is from transaction ID wraparound; the oldest tables of this one |

## Durability & Flush {#group-4}

| Command | Routes and summary |
|---|---|
| [`wal`]({{< relref "/docs/reference/wal" >}}) | `wal archive` — Where WAL is, how much sys_wal holds, and what keeps it: settings, slots, archiving |
| [`checkpoint`]({{< relref "/docs/reference/checkpoint" >}}) | The last checkpoint, timed vs requested checkpoints, who writes dirty buffers, and the settings |

## Replication & Server {#group-5}

| Command | Routes and summary |
|---|---|
| [`repl`]({{< relref "/docs/reference/repl" >}}) | Replication from this node's side: each standby's lag and the synchronous settings on a primary; receive and replay on a standby |
| [`slots`]({{< relref "/docs/reference/slots" >}}) | List replication slots or inspect one slot in detail; flag inactive or WAL-lost ones |
| [`cluster`]({{< relref "/docs/reference/cluster" >}}) | repmgr's view of the cluster (nodes, roles, upstreams, latest events), checked against this node; connects to database esrep unless -d is given |
| [`server`]({{< relref "/docs/reference/server" >}}) | `server params`; `server license` — Instance configuration and license |

## Health Check {#group-6}

| Command | Routes and summary |
|---|---|
| [`check`]({{< relref "/docs/reference/check" >}}) | Bounded health check: fatal findings first, with explicit domain coverage |
<!-- GENERATED:CLI-GROUPS-EN:END -->

## Connection and exit codes

Use `-h`/`--host`, `-p`, `-d`, `-U`, `-W`/`--password` and `--sslmode` to specify the target instance (precedence: explicit CLI flag > `KINGBASE_*` > `PG*` > defaults; password via `-W`, `KINGBASE_PASSWORD`, `PGPASSWORD` or `~/.pgpass`); use `--help` for command usage. `--json` emits machine-readable output.

Exit codes: `0` OK, `1` WARN, `2` FAIL, `3` UNKNOWN, `64` usage error, `69` connection failure.
