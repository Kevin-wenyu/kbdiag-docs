---
title: "Your first check"
description: "Build, connect, patrol and follow a canonical command."
weight: 30
---

## 1. Prepare and install {#install}

Use a KES V8R6 or V9 instance. Build using the Go version required by the source repository's go.mod, then copy the static binary to the database host. Choose GOARCH=arm64 for ARM.

```bash
git clone https://github.com/Kevin-wenyu/kbdiag.git
cd kbdiag
GOOS=linux GOARCH=amd64 CGO_ENABLED=0 go build -trimpath -o kbdiag ./cmd/kbdiag
scp kbdiag kingbase@db-host:~/kbdiag
```
On the host, use your approved OS account and `chmod +x ~/kbdiag`. Run `~/kbdiag --version` to confirm the installed binary.

## 2. Connect {#connection}

Defaults: `--host /tmp`, `-p 54321`, `-d test`, `-U system`; the socket is `/tmp/.s.KINGBASE.54321`. Use `--host <hostname>` for TCP. Passwords come from PGPASSWORD or ~/.pgpass; keep them out of command examples and shared output. `--timeout` bounds each query and `--total-timeout` bounds the whole operation, including connection.

Use an approved monitoring account. `sys_monitor` can reveal fields hidden from ordinary users; a missing privilege is reported, not silently treated as empty. TCP cannot provide local database-host filesystem measurements.

## 3. Run {#run-check}

```bash
~/kbdiag status
~/kbdiag check --html ./patrol.html
echo $?
~/kbdiag session
~/kbdiag lock --tree
~/kbdiag sql top
```
The HTML report reuses the same collected facts, omits raw SQL by default and writes atomically with mode 0600. Review it before sharing. The report begins with a simplified command/verdict header or `[OVERVIEW]`, followed by evidence and `[NEXT]`; exact layout depends on the command. See the output guide for a clearly labeled schematic and preserved real captures.

## 4. Read exit codes {#exit-codes}

| Code | Meaning |
|---|---|
| 0 | OK within collected scope |
| 1 | WARN: investigate the finding |
| 2 | FAIL: urgent finding in visible evidence |
| 3 | UNKNOWN: required evidence missing or masked |
| 64 | Invalid command or flags |
| 69 | Could not connect |

Read `$?` immediately after the command. WARN/FAIL can coexist with missing coverage; inspect both. Scope and permission gaps remain meaningful even when the exit code is 1 or 2.

## 5. Drill down {#next-check}

Use `lock --tree` then `session <pid>` for blockers; `session waits` for wait distributions; `sql top` then `sql show --id=<int64>` for cumulative workload. `object table [name]`, `vacuum` and `freeze` inspect the selected database; switch with `-d` for another database.

[Read results]({{< relref "/docs/get-started/reading-results" >}}) · [All 17 command cards]({{< relref "/docs/reference" >}})
