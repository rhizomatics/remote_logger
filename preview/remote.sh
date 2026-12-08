#!/bin/bash
# runs a command, such as preview/compose.sh up -d, in the preview's checkout in an Incus instance
# ($PREVIEW_INSTANCE, default remote-logger-preview), for dev machines with no container runtime of
# their own - see docs/developer/preview.md
set -euo pipefail
exec incus exec "${PREVIEW_INSTANCE:-remote-logger-preview}" -- \
    bash -c 'set -a; . /etc/environment; set +a; cd /opt/remote_logger && "$@"' bash "$@" </dev/null
