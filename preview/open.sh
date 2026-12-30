#!/bin/bash
# waits for the preview's Home Assistant to be seeded, then opens it in the browser, or prints its address if it can't
set -euo pipefail
preview/seed.sh # waits until it's up and seeded
url="$(mise run -q preview-slot url "${PREVIEW_INSTANCE:-remote-logger-preview}")"
echo "$url"
if command -v open >/dev/null; then open "$url"; elif command -v xdg-open >/dev/null; then xdg-open "$url"; fi
