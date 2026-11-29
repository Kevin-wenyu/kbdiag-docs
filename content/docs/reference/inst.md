---
title: "inst: instance, parameters and license"
description: "Inspect full server version/mode, pending_restart parameters and license validity, MAC and connection limit."
weight: 210
---

> **Evidence baseline**: 2.0 code and L1/L2 tests; KES V8/V9 barn live acceptance is pending, both marked **L1/L2_only**.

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

| Environment | Validation | Notes |
|---|---|---|
| KES V8 | `L1/L2_only` | Barn live acceptance pending |
| KES V9 | `L1/L2_only` | Barn live acceptance pending |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Parameter is pending restart | Verify source and change plan; schedule restart in an approved window |
| License is near expiry/expired | Ask the license administrator to verify the file and node; do not copy another node's license blindly |
| MAC mismatch or unexpected connection limit | Verify node binding and licensed connection quota with the vendor/admin |
| Version/mode differs from expectation | Verify the connection target and compare full version and `database_mode` |
