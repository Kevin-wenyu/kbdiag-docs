---
title: "check: nine-domain health patrol"
description: "Run a bounded read-only patrol and create a shareable offline static HTML report."
weight: 195
---

> **Live evidence (2026-11-29)**: V8/V9 real S1–S6, S8 and S9 fault injection and controlled stress completed; S7 permissions/compatibility were separately verified read-only. Section 4 is node-specific: primary injections are not credited to standbys. Excerpts preserve actual PIDs/counters, with sensitive values sanitized; snapshot values are not fixed thresholds.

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

HTML defaults to a privacy mode that omits raw SQL. The output uses mode 0600, a same-directory temporary file and atomic rename; check destination directory permissions before sharing.

---

## 3. SQL executed & production impact

`check` reuses one bounded set of read-only probes for its nine domains; HTML output does not rerun SQL. Role-inapplicable probes are `not_applicable`; collection failures, skipped probes and redacted fields remain distinct. The command has a total budget and does not walk application tables or object sizes.

HTML is fully static: zero JavaScript, CDN, external fonts or network links. Its CSP is `default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none'`. Go `html/template` escapes content, raw SQL is omitted by default, and files are atomically written with mode 0600.

---

## 4. Reading the output & dual-version validation matrix

Start with the overall verdict and nine-domain matrix. `covered` means evidence was collected; missing, skipped, error or redacted coverage states the limits of judgment. `not_applicable` means a role/environment does not use that probe and does not affect the verdict. WARN/FAIL findings can coexist with missing coverage.

| Node | Validation | Exact build / tested scope |
|---|---|---|
| KES V8 primary | `passed` | `KingbaseES V008R006C009B0014`; S8: inactive slot plus active synthetic-secret SQL; check WARN/1, 9/9 coverage; HTML 0600, zero scripts, strict CSP, default SQL redaction/raw opt-in verified. S9 10s budget and SIGINT tested; final clean OK/0. |
| KES V8 standby | `passed` | `KingbaseES V008R006C009B0014`; Final check OK/0, 9/9 coverage. Prior HTML smoke retained; no standby S8 fault injection. Table-level vacuum is outside this bounded nine-domain summary. |
| KES V9 primary | `passed` | `KingbaseES V009R002C016`; S8: inactive slot plus active synthetic-secret SQL; check WARN/1, 9/9 coverage; HTML 0600, zero scripts, strict CSP, default SQL redaction/raw opt-in verified. S9 10s budget and SIGINT tested; final clean OK/0. |
| KES V9 standby | `passed` | `KingbaseES V009R002C016`; Final check OK/0, 9/9 coverage. Prior HTML smoke retained; no standby S8 fault injection. Table-level vacuum is outside this bounded nine-domain summary. |


### 4.1 Real output examples and evidence scope

Sources are clean captures under local `/tmp/kbdiag-live-examples/v8/` and `v9/`, cross-checked with JSON and exit codes. Integrated code baseline: `ca116f2` (contains `a5ecce8` and `8ffcefb`). Excerpts select relevant sections; values are not invented and untested fault branches are not marked passed.

**V8 live excerpt** — `v8/s8-check.txt`, code `a5ecce8`.

```text
[OVERVIEW]
  WARN | 0 FAIL, 1 WARN | covered 9/9 | missing 0
  KingbaseES V008R006C009B0014 | primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:34:48Z

[FINDINGS]
  WARN slot.inactive
    replication slot kbdiag_w2_slot is inactive, retaining no WAL

[DOMAIN MATRIX]
  DOMAIN | STATUS | VERDICT | SUMMARY | DRILLDOWN
  connections | ok | OK | no WARN/FAIL findings | kbdiag sessions
  license | ok | OK | no WARN/FAIL findings | kbdiag license
  disk | ok | OK | no WARN/FAIL findings | kbdiag space
  replication | ok | OK | no WARN/FAIL findings | kbdiag repl
  slots | ok | WARN | replication slot kbdiag_w2_slot is inactive, retaining no WAL | kbdiag slots
  archive | ok | OK | no WARN/FAIL findings | kbdiag archive
  freeze | ok | OK | no WARN/FAIL findings | kbdiag freeze
  locks | ok | OK | no WARN/FAIL findings | kbdiag locks
  txn | ok | OK | no WARN/FAIL findings | kbdiag txn
```

**V9 live excerpt** — `v9/s8-check.txt`, code `8ffcefb`.

```text
[OVERVIEW]
  WARN | 0 FAIL, 1 WARN | covered 9/9 | missing 0
  KingbaseES V009R002C016 | primary | system@local endpoint=/tmp/.s.KINGBASE.54321 | 2026-11-29T15:33:08Z

[FINDINGS]
  WARN slot.inactive
    replication slot kbdiag_w2_slot is inactive, retaining no WAL

[DOMAIN MATRIX]
  DOMAIN | STATUS | VERDICT | SUMMARY | DRILLDOWN
  connections | ok | OK | no WARN/FAIL findings | kbdiag sessions
  license | ok | OK | no WARN/FAIL findings | kbdiag license
  disk | ok | OK | no WARN/FAIL findings | kbdiag space
  replication | ok | OK | no WARN/FAIL findings | kbdiag repl
  slots | ok | WARN | replication slot kbdiag_w2_slot is inactive, retaining no WAL | kbdiag slots
  archive | ok | OK | no WARN/FAIL findings | kbdiag archive
  freeze | ok | OK | no WARN/FAIL findings | kbdiag freeze
  locks | ok | OK | no WARN/FAIL findings | kbdiag locks
  txn | ok | OK | no WARN/FAIL findings | kbdiag txn
```

The S8 active SQL is privacy-test evidence, not a second default-threshold alarm: only slot.inactive is expected here. Default HTML omits raw SQL; it is not merely literal masking. Both variants were 0600, had no script elements and used strict CSP; the synthetic marker appeared only with explicit --html-raw-sql. Table-disabled autovacuum belongs to maint vacuum.

---

## 5. What to do next

| Signal | Next step |
|---|---|
| Domain is missing/skipped/error | Restore the probe's privileges, role applicability or connection, then rerun check |
| Domain is redacted | Verify privileges and `sys_monitor`; do not treat masked fields as empty |
| WARN/FAIL appears | Follow finding evidence and next command to verify the condition |
| Sharing HTML | Review default redaction and mode 0600; do not add raw sensitive values |
