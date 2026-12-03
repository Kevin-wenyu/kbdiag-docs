---
title: "server: instance summary, parameters and license"
description: "Inspect full KES version/mode, changed and pending_restart parameters, and license expiry, MAC, and max connections."
weight: 170
aliases: ["/docs/reference/inst/", "/docs/reference/params/", "/docs/reference/license/"]
---

Covers instance summary (`server`), non-default / `pending_restart` settings (`server params`), and license validity/binding (`server license`). Read-only: never modifies parameters, reloads configs, or restarts the instance.

## Usage

```bash
kbdiag server
kbdiag server params
kbdiag server license
kbdiag server --json
```

## Key Options

| Option | Effect |
|---|---|
| `--json` | Emit structured JSON (`inst.identity`, `inst.info`, `params.changed`, `license.info`) |

## Verdict & Reading Output

- **`FAIL` (`exit=2`)**: `license.expired` (instance still running, next startup fails). Check primary and standby licenses independently.
- **`WARN` (`exit=1`)**: `license.expiring` (within 30 days) or `params.pending_restart` (changed value only takes effect after restart; generated rollback SQL quotes dotted/reserved GUC names and backslash values safely).
- **`UNKNOWN` (`exit=3`)**: Probe failure or incomplete visibility (for example, accounts lacking superuser / `sys_read_all_settings` usage privilege even when visible file-backed rows are empty).
- **Privacy note**: `license` output and JSON display the full `license.dat` file path and bound `mac` verbatim (`not redacted`); scrub them before sharing reports externally.

## Example (KES V9 Primary, `COLUMNS=80`)

```text
params  OK  (KingbaseES V009R002C016, primary, system@local,
    endpoint=/tmp/.s.KINGBASE.54321, 2026-12-03T04:05:00Z)
[PENDING RESTART]
  0
[CHANGED]
  45 parameters not at their default (sources other than default, override and
    this connection)
  ...
  archive_command = exit 0
    source=configuration file  file=kingbase.conf:236
  archive_mode = always
    source=configuration file  file=kingbase.conf:234
```

```text
[LICENSE]
  left             171 days
  file             /data/kingbase/app/KESRealPro/V009R002C016/Server/bin/../../l
    icense.dat
  product          KingbaseES
  version          V009
  validity         180
  mac              00:00:00:00:00:00
  max connections  0
  KES checks the license only when the instance starts
  note: file path and MAC are shown verbatim (not redacted); scrub before sharing
```

## Related Commands

- `kbdiag check` — run nine-domain patrol including connections and license
- `kbdiag session` — inspect active backends against `max_connections`
- `kbdiag status` — check instance uptime, primary/standby role, and hosts
