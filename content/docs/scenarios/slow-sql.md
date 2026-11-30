---
title: "Investigate slow SQL"
description: "Separate instantaneous waits, cumulative counters and active query identity."
weight: 10
---

## Separate now from history

`session waits` describes current waits; `session` identifies active PIDs. `sql top` ranks cumulative workload, not statements proven to be slow right now. Track reset window, calls and mean/max/total before drawing a conclusion.

```bash
kbdiag session waits
kbdiag session
kbdiag sql top --by=time
kbdiag sql top --by=calls --sql-db=test --sql-user=system
kbdiag sql show --id=-7832994552598117597 --sql-db=test --sql-user=system
kbdiag session 35128
```
The queryid and PID above are the November 29 V9 example; they are not portable identifiers. Query IDs are signed int64, including negative values. Use `--id=<negative>` to avoid parsing ambiguity. `--sql-db` and `--sql-user` filter statistics; `-d` and `-U` choose the connection.

## Match identity and capability

Keep `(dbid, userid, queryid)` separate. Same queryid across users/databases must not be merged. V9's captured activity queryid matched live PID 35128; V8 lacks that activity capability and explicitly reports unavailable. Missing capability is not zero active sessions, and SQL text equality is not an identity match.

## Follow the bottleneck

For Lock waits continue with `lock --tree`; for a long maintenance phase use `progress`; for temporary-block/I/O counters compare workload and storage evidence. Missing or disabled statement tracking is UNKNOWN or unavailable, not an empty healthy workload. The S6 lab temporarily enabled tracking and restored it; the diagnostic command itself does not enable extensions or tracking.

kbdiag never runs automatic EXPLAIN. Obtain a plan manually in an approved environment and decide changes with the application owner.

[SQL captures and matrix]({{< relref "/docs/reference/sql" >}}) · [Session inspection]({{< relref "/docs/reference/session" >}})
