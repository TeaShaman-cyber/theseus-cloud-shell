#!/bin/sh
set -eu
test "$(id -un)" = exedev && test "$HOME" = /home/exedev
test "$(uname -s)/$(uname -m)" = Linux/x86_64
src=$(CDPATH='' cd -- "$(dirname "$0")/shared-tools" && pwd)
root=$HOME/.local/opt/theseus-shared-tools
mkdir -p "$root/specd"
exec 9>"$root/.install.lock"
flock 9
for name in python3.11 python3.13 python3.14 ruff biome pnpm specd elan lean lake rustup cargo-stable rustc-stable az-owner gcloud-keyring neon theseus-run theseus-doctor; do
    target=/usr/local/bin/$name
    if [ -e "$target" ] || [ -L "$target" ]; then
        if [ -L "$target" ] || ! cmp -s "$src/launcher.sh" "$target"; then
            echo "Launcher conflict: $target" >&2; exit 1
        fi
    fi
done
uv python install 3.11.18 3.13.18 3.14.10
if [ ! -x "$HOME/.local/bin/ruff" ]; then
    uv tool install --no-build ruff==0.17.6
fi
test "$("$HOME/.local/bin/ruff" --version)" = 'ruff 0.17.6'
if ! cmp -s "$src/package.json" "$root/package.json" || ! cmp -s "$src/package-lock.json" "$root/package-lock.json" ||
   ! test -x "$root/node_modules/.bin/biome" || ! test -x "$root/node_modules/.bin/pnpm"; then
    cp "$src/package.json" "$src/package-lock.json" "$root/"
    (cd "$root" && with-node24 npm ci --no-audit --no-fund)
fi
test "$(with-node24 "$root/node_modules/.bin/biome" --version)" = 'Version: 2.6.6'
test "$(with-node24 "$root/node_modules/.bin/pnpm" --version)" = 11.3.0
cp "$src/specd/package.json" "$src/specd/package-lock.json" "$src/specd/install" "$src/specd/install-local" "$root/specd/"
(cd "$root/specd" && with-node22 ./install)
test "$(with-node22 "$root/specd/node_modules/.bin/specd" --version)" = 0.2.0
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
trap 'exit 1' HUP INT TERM
if [ ! -x /usr/local/bin/shellcheck ]; then
    curl -fsSL --proto '=https' --max-time 90 https://github.com/koalaman/shellcheck/releases/download/v0.11.0/shellcheck-v0.11.0.linux.x86_64.tar.xz -o "$stage/shellcheck.tar.xz"
    printf '%s  %s\n' 8c3be12b05d5c177a04c29e3c78ce89ac86f1595681cab149b65b97c4e227198 "$stage/shellcheck.tar.xz" | sha256sum -c -
    tar -xJf "$stage/shellcheck.tar.xz" -C "$stage"
    sudo install -m 0755 "$stage/shellcheck-v0.11.0/shellcheck" /usr/local/bin/shellcheck
fi
/usr/local/bin/shellcheck --version | grep -F 'version: 0.11.0'
if [ ! -x "$HOME/.cargo/bin/rustup" ]; then
    curl -fsSL --proto '=https' --max-time 90 https://static.rust-lang.org/rustup/archive/1.29.3/x86_64-unknown-linux-gnu/rustup-init -o "$stage/rustup-init"
    printf '%s  %s\n' b1c8cb14e30889e7e2999e6b69e62d9e9b9ffc0f4df8180564d306d9680e6c55 "$stage/rustup-init" | sha256sum -c -
    chmod 0755 "$stage/rustup-init"
    "$stage/rustup-init" -y --no-modify-path --profile minimal --default-toolchain none
fi
"$HOME/.cargo/bin/rustup" toolchain install 1.100.1 --profile minimal --no-self-update --no-update
# Install elan only when absent; preserve existing project toolchain overrides.
if [ ! -x "$HOME/.elan/bin/elan" ]; then
    curl -fsSL --proto '=https' --max-time 90 https://github.com/leanprover/elan/releases/download/v4.2.3/elan-x86_64-unknown-linux-gnu.tar.gz -o "$stage/elan.tar.gz"
    printf '%s  %s\n' df0b2b3a439961ffcbb3985214365ffe40f49bc871df04dff268c7d8e21ca8b2 "$stage/elan.tar.gz" | sha256sum -c -
    tar -xzf "$stage/elan.tar.gz" -C "$stage"
    "$stage/elan-init" -y --no-modify-path --default-toolchain none
fi
if ! "$HOME/.elan/bin/elan" toolchain list | grep -qE '^leanprover/lean4:v4\.28\.0([[:space:]]|$)'; then
    "$HOME/.elan/bin/elan" toolchain install leanprover/lean4:v4.28.0
fi
(cd "$HOME" && "$HOME/.elan/bin/elan" default leanprover/lean4:v4.28.0)
"$HOME/.elan/bin/lean" +leanprover/lean4:v4.28.0 --version
# Credential wrappers are separately governed, not re-enrolled.
test -x "$HOME/.local/bin/az-owner"
test -x "$HOME/.local/bin/gcloud-keyring"
test -x "$HOME/.local/bin/neon"
test "$(with-node22 "$HOME/.local/bin/neon" --version)" = 9.11.4
for name in python3.11 python3.13 python3.14 ruff biome pnpm specd elan lean lake rustup cargo-stable rustc-stable az-owner gcloud-keyring neon theseus-run theseus-doctor; do
    sudo install -m 0755 "$src/launcher.sh" "/usr/local/bin/$name"
done
