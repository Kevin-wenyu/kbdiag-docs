---
title: "check: nine-domain health patrol"
description: "Run a bounded read-only patrol and create a shareable offline static HTML report."
weight: 195
---

> **Evidence baseline**: Patrol and HTML behavior follow 2.0 code and L1/L2 tests. KES V8/V9 barn live acceptance is pending; status remains **L1/L2_only**.

---

## 1. When to run (scope & boundaries)

Run `kbdiag check` after connecting to patrol nine domains: connections, license, disk, replication, slots, archive, freeze, locks and txn. Output explicitly distinguishes `covered`, missing, `not_applicable` and redacted coverage; missing evidence is never presented as healthy.

Use `check --html <file>` to create a static offline report for handoff or records. HTML rendering reuses the same facts and does not collect extra SQL or remediate issues.

---

## 2. Common recipes

```bash
kbdiag check
kbdiag check --json
kbdiag check --html ./patrol.html
```

HTML defaults to a privacy mode that masks SQL literals. The output uses mode 0600, a same-directory temporary file and atomic rename; check destination directory permissions before sharing.

---

## 3. SQL executed & production impact

`check` reuses one bounded set of read-only probes for its nine domains; HTML output does not rerun SQL. Role-inapplicable probes are `not_applicable`; collection failures, skipped probes and redacted fields remain distinct. The command has a total budget and does not walk application tables or object sizes.

HTML is fully static: zero JavaScript, CDN, external fonts or network links. Its CSP is `default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none'`. Go `html/template` escapes content, SQL literals are masked by default, and files are atomically written with mode 0600.

---

## 4. Reading the output & dual-version validation matrix

Start with the overall verdict and nine-domain matrix. `covered` means evidence was collected; missing, skipped, error or redacted coverage states the limits of judgment. `not_applicable` means a role/environment does not use that probe and does not affect the verdict. WARN/FAIL findings can coexist with missing coverage.

| Environment | Validation | Notes |
|---|---|---|
| KES V8 | `L1/L2_only` | Barn live acceptance pending |
| KES V9 | `L1/L2_only` | Barn live acceptance pending |

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Domain is missing/skipped/error | Restore the probe's privileges, role applicability or connection, then rerun check |
| Domain is redacted | Verify privileges and `sys_monitor`; do not treat masked fields as empty |
| WARN/FAIL appears | Follow finding evidence and next command to verify the condition |
| Sharing HTML | Review default redaction and mode 0600; do not add raw sensitive values |
