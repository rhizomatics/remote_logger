#!/bin/bash
# creates (or recreates) the preview's Incus instance from scratch in a free preview slot, with
# Remote Logger's main branch, ha_repl_server and an OpenObserve to log to installed - see docs/developer/preview.md
set -euo pipefail
name="${PREVIEW_INSTANCE:-remote-logger-preview}"
cd "$(dirname "$0")/.."
ha_repl="${HA_REPL_VERSION:-1.7.0}"

mise run -q preview-slot launch ghcr:home-assistant/home-assistant:stable "$name" \
    --service homeassistant --repo remote_logger --replace
where="$(preview/where.sh)"

for _ in $(seq 1 30); do incus exec "$where" -- test -d /config </dev/null && break; sleep 2; done

incus file push preview/homeassistant/configuration.yaml "$where/config/configuration.yaml"
incus exec "$where" -- mkdir -p /opt/remote_logger </dev/null
incus exec "$where" -- git clone -q https://github.com/rhizomatics/remote_logger.git /opt/remote_logger </dev/null
incus exec "$where" -- mkdir -p /config/custom_components </dev/null
incus exec "$where" -- ln -sf /opt/remote_logger/custom_components/remote_logger /config/custom_components/remote_logger </dev/null
incus exec "$where" -- python3 -c "
import io, os, shutil, urllib.request, zipfile
version = '$ha_repl'
target = '/config/custom_components/ha_repl_server'
url = f'https://github.com/rhizomatics/homeassistant-repl/releases/download/v{version}/ha_repl_server.zip'
archive = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(url).read()))
shutil.rmtree(target, ignore_errors=True)
archive.extractall(target)
open(os.path.join(target, '.version'), 'w').write(version)
print('Installed ha_repl_server', version)
" </dev/null
incus file push --mode 755 preview/openobserve.sh "$where/tmp/openobserve.sh"
incus exec "$where" -- /tmp/openobserve.sh </dev/null
incus restart "$where"
