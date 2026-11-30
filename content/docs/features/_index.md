---
title: "Capabilities"
description: "Choose among 17 canonical commands by question and scope."
weight: 20
---

Start with the question and scope. `check` is a bounded nine-domain patrol, not a full table-by-table audit.

## Entry points {#group-0}

| Command | Question / drill-down |
|---|---|
| [`status`]({{< relref "/docs/reference/status" >}}) | First look: identity, role, connections and coverage |
| [`check`]({{< relref "/docs/reference/check" >}}) | Bounded nine-domain patrol; check --html patrol.html |

## Runtime & concurrency {#group-1}

| Command | Question / drill-down |
|---|---|
| [`session`]({{< relref "/docs/reference/session" >}}) | session <pid>; session waits |
| [`lock`]({{< relref "/docs/reference/lock" >}}) | lock <pid>; lock --tree; lock --table <table> |
| [`txn`]({{< relref "/docs/reference/txn" >}}) | Transaction horizons; txn --xid=<id>; txn --gid=<gid> |
| [`progress`]({{< relref "/docs/reference/progress" >}}) | Running VACUUM, CREATE INDEX, CLUSTER and CHECKPOINT phases |

## Workload {#group-2}

| Command | Question / drill-down |
|---|---|
| [`sql`]({{< relref "/docs/reference/sql" >}}) | sql top; sql show --id=<int64>; cumulative statistics |

## Storage & objects {#group-3}

| Command | Question / drill-down |
|---|---|
| [`space`]({{< relref "/docs/reference/space" >}}) | Local filesystems, WAL, databases and tablespaces |
| [`object`]({{< relref "/docs/reference/object" >}}) | object summary; object table/index/seq [name] |
| [`vacuum`]({{< relref "/docs/reference/vacuum" >}}) | Current-database dead tuples and autovacuum; --schema |
| [`freeze`]({{< relref "/docs/reference/freeze" >}}) | Instance database ages and current-database table ages |

## Persistence & writes {#group-4}

| Command | Question / drill-down |
|---|---|
| [`wal`]({{< relref "/docs/reference/wal" >}}) | WAL position, volume and retention; wal archive |
| [`checkpoint`]({{< relref "/docs/reference/checkpoint" >}}) | Checkpoint, bgwriter and backend write counters |

## Replication & server {#group-5}

| Command | Question / drill-down |
|---|---|
| [`repl`]({{< relref "/docs/reference/repl" >}}) | Local kernel streaming replication, sync state and gaps |
| [`slots`]({{< relref "/docs/reference/slots" >}}) | Slots and consumers; slots <name> |
| [`cluster`]({{< relref "/docs/reference/cluster" >}}) | External repmgr topology; defaults to esrep |
| [`server`]({{< relref "/docs/reference/server" >}}) | Server summary; server params; server license |

## Scope and interpretation

`session`, `lock`, `txn`, `progress`, `repl`, `slots` and `server` describe the connected instance. Lock object names are resolved only for the connected database or shared objects. `object` and `vacuum` describe the current database. `freeze` combines instance database ages with current-database tables. `space` includes local-only filesystem facts. `cluster` uses the repmgr metadata database, normally esrep.

`sql` ranks cumulative statistics, separated by `(dbid, userid, queryid)`; it is not a slow-query log. `profile`, `trace`, `bundle`, `triage`, `history` and deeper 2.1/2.2 extensions are future work, not released commands in this reference.
