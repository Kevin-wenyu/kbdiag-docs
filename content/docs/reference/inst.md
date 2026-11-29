---
title: "inst: instance, parameters and license"
description: "Inspect full server version/mode, pending_restart parameters and license validity, MAC and connection limit."
weight: 210
---

> **Live evidence (2026-11-29)**: V8/V9 real S1–S6, S8 and S9 fault injection and controlled stress completed; S7 permissions/compatibility were separately verified read-only. Section 4 is node-specific: primary injections are not credited to standbys. Excerpts preserve actual PIDs/counters, with sensitive values sanitized; snapshot values are not fixed thresholds.

---

## 1. When to run (scope & boundaries)

`kbdiag inst` shows the instance summary, including full server version and `database_mode`. `inst params` lists changed settings and `pending_restart`; `inst license` checks validity, bound MAC and maximum connections. These commands inspect the connected instance only; check primary and standby licenses separately.

KES may keep the current process running after license expiry, while the next startup can fail. `pending_restart` means a setting requires restart; kbdiag does not change parameters or restart the server.

---

## 2. Common recipes

```bash
kbdiag inst
kbdiag inst params
kbdiag inst license
kbdiag inst --json
```

Use global connection flags to reach the intended node. License MAC/path and parameter sources can be sensitive operational data; store and share output under your organization's rules.

---

## 3. SQL executed & production impact

Reads instance identity, configuration sources and license information; it does not run `ALTER SYSTEM`, reload or restart. Privileges may hide source files or superuser-only settings, and missing information is not treated as unset.

The summary exposes full version and mode for capability awareness. Each node reads its own license file. The MAC is a license-binding field and should not be shared publicly.

---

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

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Parameter is pending restart | Verify source and change plan; schedule restart in an approved window |
| License is near expiry/expired | Ask the license administrator to verify the file and node; do not copy another node's license blindly |
| MAC mismatch or unexpected connection limit | Verify node binding and licensed connection quota with the vendor/admin |
| Version/mode differs from expectation | Verify the connection target and compare full version and `database_mode` |
