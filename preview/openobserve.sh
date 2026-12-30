#!/bin/sh
# installs OpenObserve in the preview, beside Home Assistant, and starts it with the container - run
# inside the instance by provision.sh
set -eu
version=1.2.0
sha256=f24ab97e3b1ae6a9884f2b2ed27ae9c484b8ce54ddcec3428d9eab864419420f

cd /tmp
wget -q -O openobserve.tar.gz \
    "https://downloads.openobserve.ai/releases/openobserve/v$version/openobserve-v$version-linux-amd64-musl.tar.gz"
echo "$sha256  openobserve.tar.gz" | sha256sum -c - >/dev/null
tar -xzf openobserve.tar.gz -C /usr/local/bin openobserve
rm openobserve.tar.gz

# a service of the Home Assistant image's own supervisor, s6, with caches sized for a preview
mkdir -p /etc/services.d/openobserve
cat >/etc/services.d/openobserve/run <<'RUN'
#!/bin/sh
export ZO_ROOT_USER_EMAIL=preview@example.com ZO_ROOT_USER_PASSWORD=Preview-logs-1
export ZO_HTTP_PORT=8080 ZO_DATA_DIR=/opt/openobserve/ RUST_LOG=warn ZO_TELEMETRY=false
export ZO_MEMORY_CACHE_MAX_SIZE=64 ZO_MEMORY_CACHE_DATAFUSION_MAX_SIZE=128 ZO_MEM_TABLE_MAX_SIZE=64
exec /usr/local/bin/openobserve
RUN
chmod +x /etc/services.d/openobserve/run
