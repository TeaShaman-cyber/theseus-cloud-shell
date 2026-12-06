#!/bin/sh
# Install two pinned upstream runtimes without modifying distro Node or service paths.
set -eu
test "$(id -u)" = 0 || { echo 'Run with sudo' >&2; exit 1; }
test "$(uname -s)/$(uname -m)" = Linux/x86_64 || { echo 'Unsupported platform' >&2; exit 1; }
umask 022
root=/opt/theseus/node
install -d -m 0755 "$root"
stage=$(mktemp -d "$root/.stage.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
trap 'exit 1' HUP INT TERM
# Prevent overlapping installs.
exec 9>"$root/.install.lock"
flock 9
install_runtime() {
    version=$1
    digest=$2
    archive=node-"$version"-linux-x64.tar.xz
    dest="$root/$version"
    if [ -e "$dest" ] || [ -L "$dest" ]; then
        test ! -L "$dest"
        test "$(cat "$dest/.theseus-archive-sha256")" = "$digest"
        test "$("$dest/bin/node" --version)" = "$version"
        return
    fi
    curl --fail --silent --show-error --location --proto '=https' --max-time 180 \
        "https://nodejs.org/dist/$version/$archive" -o "$stage/$archive"
    printf '%s  %s\n' "$digest" "$stage/$archive" | sha256sum -c -
    tar -xJf "$stage/$archive" -C "$stage" --no-same-owner --no-same-permissions
    extracted="$stage/node-$version-linux-x64"
    test "$("$extracted/bin/node" --version)" = "$version"
    printf '%s\n' "$digest" > "$extracted/.theseus-archive-sha256"
    mv -T "$extracted" "$dest"
    rm -- "$stage/$archive"
}
cat > "$stage/launcher" <<'LAUNCHER'
#!/bin/sh
set -eu
case "${0##*/}" in
    node22|npm22|npx22|with-node22) version=v22.23.5 ;;
    node24|npm24|npx24|with-node24) version=v24.23.0 ;;
    *) echo 'Unknown Node launcher' >&2; exit 2 ;;
esac
bin=/opt/theseus/node/$version/bin
export PATH="$bin:$PATH"
case "${0##*/}" in
    node*) exec "$bin/node" "$@" ;;
    npm*) exec "$bin/npm" "$@" ;;
    npx*) exec "$bin/npx" "$@" ;;
    with-node*) test "$#" -gt 0 || { echo 'Supply a command' >&2; exit 2; }; exec "$@" ;;
esac
LAUNCHER
# Fail before changing anything if another owner already uses these launcher names.
for major in 22 24; do
    for name in node npm npx with-node; do
        target=/usr/local/bin/$name$major
        if [ -e "$target" ] || [ -L "$target" ]; then
            test ! -L "$target" && cmp -s "$stage/launcher" "$target" || {
                echo "Launcher conflict: $target" >&2; exit 1;
            }
        fi
    done
done
install_runtime v22.23.5 cdeb8670a0c81f51b4dc4ac61919f9b1ad917b304bf8221eb939570663d240f8
install_runtime v24.23.0 2fc22187ff0f84142061112bb34fa8e1f5161172f0735b8aa98ba45917fa2369
for major in 22 24; do
    for name in node npm npx with-node; do
        install -m 0755 "$stage/launcher" "/usr/local/bin/$name$major"
    done
done
