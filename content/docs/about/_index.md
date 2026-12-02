---
title: "About kbdiag"
description: "Purpose, supported builds and operating boundaries."
weight: 10
---

## Purpose {#purpose}

kbdiag translates KingbaseES system evidence into a verdict, supporting facts and the next diagnostic command. It serves DBAs, operations teams and scripts handling sessions, locks, transaction horizons, workload, storage and replication.

## Runtime and requirements {#requirements}

One static Linux amd64/arm64 binary speaks the database protocol directly; the database host needs no ksql, Go runtime or agent service. Supported families are **KES V8R6 + V9**; retained lab evidence identifies `V008R006C009B0014` and `V009R002C016`. SQL variants follow detected views, columns, mode and xid width, rather than a guessed version number. repmgr is optional and isolated in `cluster`.

## Operating boundaries {#boundaries}

The diagnostic connection is read-only, uses a 500ms lock timeout, a total budget and cancellation. kbdiag does not run repairs, terminate sessions or execute online EXPLAIN ANALYZE. Some bounded exact-size requests can take relation locks; review the object card before opting in.

`point`, `counter`, `delta` and `estimate` describe different evidence windows. Missing or masked evidence is explicit; a visible FAIL never hides missing coverage. Every run is a snapshot, not continuous monitoring. `check --html` produces an offline static file with mode 0600 and no JavaScript; raw SQL is omitted by default.

## Evidence and next step {#next}

Each field card states node, build, permissions and fault coverage. A primary injection does not validate a standby; `L1/L2_only` and `not_run` remain visible. The frozen shell line is separate from the Go v2 tool.

[Run your first check]({{< relref "/docs/get-started" >}})
