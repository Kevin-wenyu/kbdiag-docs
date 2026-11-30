---
title: "Command field cards"
description: "17 canonical commands, six groups, one bilingual field card per command."
weight: 10
---

The locked explicit tree contains **17** canonical top-level commands (2 + 4 + 1 + 4 + 2 + 4). Each card has five sections: scope, recipes, SQL/impact, evidence/matrix, and next steps. Legacy URLs redirect to these cards; hidden CLI aliases and stable JSON operation IDs do not create extra sidebar pages.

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

## Connection and evidence

Use `--host`, `-p`, `-d` and `-U` for the target; password via PGPASSWORD or ~/.pgpass. `--json` provides stable structured evidence; `--debug` provides probe metadata without bound values or credentials. Exit codes: 0 OK, 1 WARN, 2 FAIL, 3 UNKNOWN, 64 usage, 69 connection failure.

Historical real captures retain their original CLI names and counters. Current recipes use the canonical tree. Node-specific matrices distinguish smoke, real fault injection and untested boundaries; a renamed card is not a new test run.
