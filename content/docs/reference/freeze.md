---
title: "freeze: XID and multixact wraparound age"
linkTitle: "freeze"
description: "Compare instance-wide database XID/MXID ages against freeze limits and list the oldest relations in the current database."
weight: 110
---

Inspects database-wide `datfrozenxid` / `datminmxid` ages across the cluster and relation `relfrozenxid` / `relminmxid` ages in the current database. Read-only: never runs `VACUUM FREEZE`.

## Usage

```bash
kbdiag freeze
kbdiag freeze --schema app --limit 20
kbdiag -d otherdb freeze
kbdiag freeze --json
```

## Key Options

| Option | Effect |
|---|---|
| `--schema name` | Filter table listing to specific schema(s); database-level freeze stays instance-wide |
| `--all-schemas` | Show all schemas in the current database (same as default table coverage; conflicts with `--schema`) |
| `--limit N` | Show at most N oldest relations (default `20`, `0` for unlimited; DB judgment covers all DBs) |
| `--json` | Emit structured JSON (`freeze.limits`, `freeze.databases`, `freeze.tables`) |

## Verdict & Reading Output

- **`FAIL` (`exit=2`)**: On 32-bit XID kernels (e.g. KES V8), database XID/MXID age reached the hard stop limit (`2146483647` / `2147483547`). Writes fail and single-user maintenance may be required.
- **`WARN` (`exit=1`)**: Database age exceeded `autovacuum_freeze_max_age` or `autovacuum_multixact_freeze_max_age`; anti-wraparound autovacuum is due or blocked.
- **`UNKNOWN` (`exit=3`)**: Limits, databases, or tables probes incomplete/failed (`freeze.limits`, `freeze.databases`, or `freeze.tables`).
- **64-bit XID note**: On KES V9 64-bit XID servers, kbdiag detects `xid` width cleanly and skips the PG12 32-bit stop limit (`xid stop limit: 64-bit xid`).

## Example (KES V9 Primary, excerpt, `COLUMNS=80`)

```text
freeze  OK  (KingbaseES V009R002C016, primary, system@local,
    endpoint=/tmp/.s.KINGBASE.54321, db=test, 2026-12-06T15:17:51Z)

SCOPE
-----
  schemas=all (current database; pass --schema to narrow tables)

LIMITS
------
  autovacuum_freeze_max_age           : 10000000000
  autovacuum_multixact_freeze_max_age : 20000000000
  xid stop limit                      : 64-bit xid (32-bit PG12 stop limit not
    applicable)

DATABASES
---------
  count : 7
  name        xid age  of freeze max  mxid age  xids left
  ----------  -------  -------------  --------  ---------
  esrep        145141             0%         0          -
  kingbase     145141             0%         0          -
  oneta_demo   145141             0%         0          -
  security     145141             0%         0          -
  template0    145141             0%         0          -
  template1    145141             0%         0          -
  test         145141             0%         0          -

TABLES IN TEST
--------------
  count : 174 (oldest first)
  row 1
    relation    : information_schema.sql_features
    kind        : table
    xid age     : 145141
    mxid age    : 0
    heap (est.) : 56 kB
  ...
```

## Related Commands

- [`kbdiag vacuum`]({{< relref "/docs/reference/vacuum" >}}) — dead tuples and autovacuum blockers in the current database
- [`kbdiag txn`]({{< relref "/docs/reference/txn" >}}) — oldest running transaction or 2PC holding back freeze horizon
- [`kbdiag slots`]({{< relref "/docs/reference/slots" >}}) — inactive replication slots retaining `xmin`
