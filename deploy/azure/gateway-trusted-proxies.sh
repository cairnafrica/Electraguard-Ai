#!/bin/sh
# Runs before nginx renders its templates (the nginx image runs /docker-entrypoint.d/*.sh in
# order). Turns ELECTRAGUARD_TRUSTED_PROXY_CIDR, one address range or a comma-separated list,
# into one set_real_ip_from line each, so the gateway takes the client address from
# X-Forwarded-For only when the connection comes from Container Apps' own proxy.
#
# With a virtual network this is the apps subnet. Without one Azure picks the proxy's
# addresses, so main.bicep passes the private ranges instead. Anything that is not an IPv4
# address range is refused, so the setting cannot add other nginx directives.
set -eu

out=/etc/nginx/conf.d/00-trusted-proxies.conf
ranges=${ELECTRAGUARD_TRUSTED_PROXY_CIDR:-}
[ -n "$ranges" ] || { echo "ELECTRAGUARD_TRUSTED_PROXY_CIDR is empty." >&2; exit 1; }

: > "$out"
old_ifs=$IFS
IFS=,
for range in $ranges; do
  if ! printf '%s\n' "$range" | grep -Eq '^([0-9]{1,3}\.){3}[0-9]{1,3}/[0-9]{1,2}$'; then
    echo "Not an IPv4 address range: $range" >&2
    exit 1
  fi
  printf 'set_real_ip_from %s;\n' "$range" >> "$out"
done
IFS=$old_ifs
