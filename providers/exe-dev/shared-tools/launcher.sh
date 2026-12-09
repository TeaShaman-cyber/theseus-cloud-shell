#!/bin/sh
set -eu
test "$(id -un)" = exedev && test "$HOME" = /home/exedev || { echo 'Theseus user tool: run as exedev, not sudo' >&2; exit 1; }
root=$HOME/.local/opt/theseus-shared-tools
name=${0##*/}
case "$name" in
    python3.11|python3.13|python3.14)
        case "$name" in
            python3.11) v=3.11.18 ;;
            python3.13) v=3.13.18 ;;
            python3.14) v=3.14.10 ;;
        esac
        exec "$HOME/.local/share/uv/python/cpython-$v-linux-x86_64-gnu/bin/$name" "$@" ;;
    ruff) exec "$HOME/.local/bin/ruff" "$@" ;;
    biome|pnpm) exec with-node24 "$root/node_modules/.bin/$name" "$@" ;;
    specd) exec with-node22 "$root/specd/node_modules/.bin/specd" "$@" ;;
    elan|lean|lake) exec "$HOME/.elan/bin/$name" "$@" ;;
    rustup) exec "$HOME/.cargo/bin/rustup" "$@" ;;
    cargo-stable) exec "$HOME/.cargo/bin/rustup" run 1.100.1 cargo "$@" ;;
    rustc-stable) exec "$HOME/.cargo/bin/rustup" run 1.100.1 rustc "$@" ;;
    az-owner|gcloud-keyring) exec "$HOME/.local/bin/$name" "$@" ;;
    neon) exec with-node22 "$HOME/.local/bin/neon" "$@" ;;
    theseus-run)
        test "$#" -gt 0 || { echo 'Usage: theseus-run COMMAND [ARGS...]' >&2; exit 2; }
        export PATH="/opt/theseus/node/v22.23.5/bin:$HOME/.cargo/bin:$HOME/.elan/bin:$HOME/.local/bin:/usr/local/bin:$PATH"
        exec "$@" ;;
    theseus-doctor)
        printf '%s\n' 'Managed shell: theseus-run COMMAND (Node22); with-node24 COMMAND for Node24.' \
          'Azure: az-owner account show; raw az is not the governed route. Do not run az login.' \
          'Google: gcloud-keyring; do not create persistent cloud credential caches.' \
          'Neon: neon --profile theseus-monitoring-admin; existing OAuth keyring profile.' \
          'Project dependencies: use repository lockfiles; SpecD native ABI must match.'
        for tool in node22 node24 npm22 npm24 python3.11 python3.12 python3.13 python3.14 uv ruff biome pnpm specd shellcheck elan lean lake rustup cargo-stable rustc-stable az-owner gcloud-keyring neon; do
            if path=$(command -v "$tool"); then printf '%s %s\n' "$tool" "$path"; else printf 'MISSING %s\n' "$tool"; fi
        done ;;
    *) echo 'Unknown Theseus tool launcher' >&2; exit 2 ;;
esac
