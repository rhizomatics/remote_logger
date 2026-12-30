---
icon: material/weight
title: Heavy Tests
description: Tests that send to a real log store, run on demand and before every release.
---
# Heavy Tests

The standard tests need no network or running services, so they can check what Remote Logger sends, but not what a
log store makes of it. The heavy tests do that: they set up Remote Logger in a test Home Assistant, send events and
errors to a real log store, and check the records it holds.

```bash
mise run test-heavy              # all of them
mise run test-heavy -k otlp      # arguments go to pytest
```

`uv run pytest` leaves them out. They run on GitHub:

* **Before every release**, pre-releases included: `release.yml` builds nothing until they pass.
* **On demand**, for any branch: run *Heavy tests* from the Actions tab, or `gh workflow run heavy-tests.yml --ref <branch>`.

## Log Stores

| Store | Transports | Runs as |
|-------|------------|---------|
| [VictoriaLogs](https://docs.victoriametrics.com/victorialogs/) | Syslog over UDP and TCP, with and without strict mode, and OTLP | A single program, started empty for each test on free local ports |

`.mise/tasks/test-heavy` downloads the VictoriaLogs version it pins, checks its SHA-256, and keeps it in `~/.cache/remote_logger`.
To use another, set `VICTORIA_LOGS_BIN` to its path. The version is raised by hand, with its checksums.

## Adding a Log Store

The tests in `tests/heavy/test_log_stores.py` are the same for every store. To add one, subclass `LogStore` in
`tests/heavy/stores.py`, with how to start and stop it, the connection settings to send to it, and how to read back
its records, then add it to `STORES`. Modes a store doesn't take are skipped.

Where a store can't hold something correctly, mark that case as a strict expected failure with the reason, so a
version that fixes it is noticed.
