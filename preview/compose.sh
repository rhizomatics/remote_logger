#!/bin/bash
# compose ($COMPOSE, e.g. "podman compose"; defaults to docker compose) for the preview
set -euo pipefail
cd "$(dirname "$0")/.."
exec ${COMPOSE:-docker compose} -f preview/compose.yaml "$@"
