#!/bin/sh
set -eu
export PATH=/bin:/usr/bin:/sbin:/usr/sbin:/exe.dev/bin:/usr/local/bin
for p in python3.11:3.11.18 python3.13:3.13.18 python3.14:3.14.10; do
    test "$("${p%:*}" -c 'import platform; print(platform.python_version())')" = "${p#*:}"
done
test "$(ruff --version)" = 'ruff 0.17.6'
test "$(biome --version)" = 'Version: 2.6.6'
test "$(pnpm --version)" = 11.3.0
test "$(specd --version)" = 0.2.0
with-node22 node -e 'const DB=require(process.argv[1]); new DB(":memory:").close()' "$HOME/.local/opt/theseus-shared-tools/specd/node_modules/better-sqlite3"
shellcheck --version | grep -F 'version: 0.11.0'
rustc-stable --version | grep -F 'rustc 1.100.1 '
cargo-stable --version | grep -F 'cargo 1.100.1 '
# Inventory only: invoking lean/lake can implicitly install a toolchain.
elan --version | grep -F 'elan '
elan toolchain list
test "$(theseus-run node -v)" = v22.23.5
test "$(theseus-run with-node24 node -v)" = v24.23.0
theseus-run cargo -V | grep -F 'cargo 1.100.1 '
test "$(command -v az-owner)" = /usr/local/bin/az-owner
test "$(command -v gcloud-keyring)" = /usr/local/bin/gcloud-keyring
theseus-doctor | grep -F 'Azure: az-owner account show'
test "$(command -v neon)" = /usr/local/bin/neon
test "$(neon --version)" = 9.11.4
theseus-doctor | grep -F 'neon /usr/local/bin/neon'

printf '%s\n' 'SHARED_TOOLS PASS'
