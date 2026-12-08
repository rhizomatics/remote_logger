#!/bin/bash
# waits for the preview in the Incus container to finish seeding, then opens its Home Assistant in the browser
set -euo pipefail
cd "$(dirname "$0")/.."
code=$(preview/remote.sh podman wait remote-logger-preview-seed-1)
if [ "$code" != 0 ]; then
    echo "Seeding failed: preview/remote.sh preview/compose.sh logs seed" >&2
    exit 1
fi
url=$(preview/remote.sh bash -c 'echo "http://${PREVIEW_HOST:-localhost}:${HA_PORT:-9124}"')
echo "$url"
open "$url"
