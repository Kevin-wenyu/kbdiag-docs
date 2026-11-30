---
title: "Read the evidence"
description: "ASCII layout, verdict, coverage, scope and preserved lab evidence."
weight: 10
---

## Layout

The following is a **schema, not captured output**. ASCII brackets, separators and `+-` branches keep terminal output readable. Some detailed views begin with a short command/verdict header; domain views start with `[OVERVIEW]`. Long build and target details may occupy a context line.

```text
[OVERVIEW]
  <VERDICT> | <operation ID>
  <role> | <user>@<location> | <collected_at> | db=<database>
[FINDINGS]
  <level> <finding_id>: <symptom>
[NEXT]
  kbdiag session <pid>
```
The operation ID may retain a historical name such as `inst.summary` even when the canonical CLI route is `server`. Scripts use stable JSON fields and finding IDs rather than parsing terminal wording.

## Verdict, scope and missing evidence

Read the actual target, timestamp and coverage before the rows. `point` is a snapshot, `counter` accumulates since reset, `delta` compares samples, and `estimate` is approximate. Missing reset time limits interpretation. A current-database table check says nothing about tables in other databases.

`redacted[]` records permission masking; `skipped` and `error` identify uncollected probes. `not_applicable` is role/environment inapplicability, not failure. FAIL or WARN can win the overall verdict while missing evidence stays visible. `?` is not zero and `-` is not proof of a healthy value.

## Real V8/V9 evidence

The field cards preserve dated sanitized captures and exact build/node matrices. They retain original labels and command suggestions to avoid presenting edited output as a new run; section 2 of each card gives current canonical recipes. The November 29 S8 `check` capture records an inactive slot, WARN/1 and covered 9/9 on both primaries. This is lab evidence, not a production claim. No wraparound, disk exhaustion or expired-license injection is implied.

[Read the real check captures]({{< relref "/docs/reference/check" >}}) · [Inspect the real session captures]({{< relref "/docs/reference/session" >}})

## JSON and the next step

Run `kbdiag check --json` or `kbdiag session <pid> --json`. A report carries `command`, `verdict`, `context`, `findings`, `data` and `redacted`; inspect per-probe status, columns, rows and truncation. JSON operation IDs stay compatible across CLI renames. `[NEXT]` and finding verify actions direct the next diagnostic step. Suggested SQL is for human review and is never executed automatically.

[Return to quick start]({{< relref "/docs/get-started" >}})
