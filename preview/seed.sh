#!/bin/bash
# waits until the preview's Home Assistant is up, and seeds it if it hasn't been, with the address a browser
# reaches its OpenObserve by - see docs/developer/preview.md
set -euo pipefail
logs="$(mise run -q preview-slot url "${PREVIEW_INSTANCE:-remote-logger-preview}" --service web)"
exec "$(dirname "$0")/remote.sh" python3 preview/seed.py --url http://localhost:8123 \
    --query-url "$logs/web/logs?org_identifier=default"
