<!-- hq:begin -->
<!-- Generated in rhizomatics/hq (lines/homeassistant/agents.md) and copied in by sync-admin: change it there, never here. -->

This repo is a Rhizomatics product on the [Home Assistant line](https://hq.rhizomatics.org.uk/lines/homeassistant/), run
from [Rhizomatics HQ](https://hq.rhizomatics.org.uk/). HQ's policies are the rules here, and this file adds only what is
particular to the repo. Read the policies a task touches before starting it:

- [Development](https://hq.rhizomatics.org.uk/policies/development/): How a change to a product is made and checked:
  recorded decisions first, tests, a running instance, the standard commands.
- [Design](https://hq.rhizomatics.org.uk/policies/design/): RFCs, design principles and roadmaps in each product repo's
  `docs/`, where decisions are written down, and pull requests checked against them.
- [Agent instructions](https://hq.rhizomatics.org.uk/policies/agent_instructions/): One AGENTS.md at each repo's root:
  HQ's block, then only what is particular to the repo. No CLAUDE.md, symlinks or copied agents.
- [Home Assistant Alignment](https://hq.rhizomatics.org.uk/policies/hass-alignment/): Home Assistant components as
  exemplary citizens: Quality Scale, UI configuration, new features within the month.
- See also the [Home Assistant strategy](https://hq.rhizomatics.org.uk/strategies/homeassistant/) for where the line is
  heading, and [every policy](https://hq.rhizomatics.org.uk/policies/).

Standard commands ([Development](https://hq.rhizomatics.org.uk/policies/development/#standard-commands)); below, this
file lists any that differ:

- Install, as CI does: `uv sync --all-extras --dev`
- Run the tests: `uv run pytest`
- Lint and fix: `uv run ruff check --fix`
- Format: `uv run ruff format`
- Type check: `uv run mypy <package>`, `uv run ty check`
- Spell check: `uv run codespell`
- Every pre-commit hook on staged files: `prek run`
- Build the docs without a server: `uv run --group docs properdocs build`
- Check each integration module's coverage, after the tests (Home Assistant components): `mise run coverage-modules`
- Refresh dependencies and tools: `mise run refresh`

<!-- hq:end -->

## Remote Logger

A Home Assistant integration that sends Home Assistant's logs and events to a Syslog or OpenTelemetry collector. The
OpenTelemetry side follows the current [OTLP](https://opentelemetry.io/docs/specs/otlp/) specification.

Check behaviour in the preview environment: `mise run preview-start` runs Home Assistant with this checkout's Remote
Logger and `ha_repl_server`, and an OpenObserve to send to (`docs/developer/preview.md`).

Run the heavy tests, `mise run test-heavy`, after changing what's sent: they check what a real log store makes of it
(`docs/developer/heavy_tests.md`). `uv run pytest` leaves them out, and every release waits for them.
