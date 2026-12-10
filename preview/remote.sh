#!/bin/bash
# runs a command, such as git pull, in the preview's checkout inside remote-logger-preview
# ($PREVIEW_INSTANCE, default remote-logger-preview), on the incus client's default remote - see
# docs/developer/preview.md
set -euo pipefail
exec incus exec "${PREVIEW_INSTANCE:-remote-logger-preview}" -- \
    bash -c 'cd /opt/remote_logger && "$@"' bash "$@" </dev/null
