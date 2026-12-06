#!/bin/sh
# Live guest acceptance; run as ordinary user with the native MCP PATH.
set -eu
export PATH=/bin:/usr/bin:/sbin:/usr/sbin:/exe.dev/bin:/usr/local/bin
for major in 22 24; do
    case "$major" in
        22) expected=v22.23.5 ;;
        24) expected=v24.23.0 ;;
    esac
    test "$(node"$major" --version)" = "$expected"
    test "$(with-node"$major" node --version)" = "$expected"
    test "$(npm"$major" --version)" = "$(with-node"$major" npm --version)"
    test "$(npx"$major" --version)" = "$(with-node"$major" npx --version)"
    test "$(with-node"$major" sh -c 'command -v node')" = "/opt/theseus/node/$expected/bin/node"
    test "$(with-node"$major" node -p 'process.versions.node')" = "${expected#v}"
    printf 'NODE%s PASS\n' "$major"
done
