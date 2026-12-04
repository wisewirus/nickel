#!/usr/bin/env bash
set -euo pipefail
umask 022

if [[ $# != 2 ]]; then
    echo "Usage: $0 <portable Linux binary> <output directory>" >&2
    exit 2
fi

binary=$(realpath -- "$1")
output=$2
assets=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
project=$(cd -- "$assets/../.." && pwd)
version=$("$binary" --version)
version=${version#Nickel }
dpkg --validate-version "$version"
architecture=$(dpkg --print-architecture)
staging=$(mktemp -d)
trap 'rm -rf -- "$staging"' EXIT

install -d -m 0755 "$staging/DEBIAN"
install -Dm755 "$binary" "$staging/usr/bin/nickel-editor"
install -Dm644 "$assets/nickel.desktop" "$staging/usr/share/applications/nickel.desktop"
install -Dm644 "$assets/nickel.png" "$staging/usr/share/icons/hicolor/256x256/apps/nickel-editor.png"
doc="$staging/usr/share/doc/nickel-editor"
install -Dm644 "$project/LICENSE" "$doc/copyright"
install -m 0644 "$project/src/nickel/assets"/OFL-*.txt "$doc/"

cat > "$staging/DEBIAN/control" <<EOF
Package: nickel-editor
Version: $version
Architecture: $architecture
Maintainer: Nickel contributors <wisewirus@users.noreply.github.com>
Section: editors
Priority: optional
Installed-Size: $(du -sk "$staging" | cut -f1)
Depends: libc6 (>= 2.36), libdbus-1-3, libegl1, libfontconfig1, libfreetype6,
 libgl1, libglib2.0-0 | libglib2.0-0t64, libgssapi-krb5-2, libwayland-client0,
 libwayland-cursor0, libx11-6, libx11-xcb1, libxcb-cursor0, libxcb-glx0,
 libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-randr0, libxcb-render-util0,
 libxcb-shape0, libxcb-sync1, libxcb-xfixes0, libxcb-xkb1, libxkbcommon0, libxkbcommon-x11-0
Homepage: https://github.com/wisewirus/nickel
Description: Keyboard-first Markdown writing app
 Nickel is a native Markdown editor with rich text editing, document
 recovery, paragraph alternatives, and PDF export.
EOF

chmod 0755 "$staging"
mkdir -p -- "$output"
dpkg-deb --root-owner-group --build "$staging" "$output/nickel-editor_${version}_${architecture}.deb"
