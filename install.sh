#!/usr/bin/env bash
# Install or update Lyra for the current user only. Never uses sudo.
# usage: ./install.sh [app folder]     install or update (default: the app next to this script)
#        ./install.sh --rollback       go back to the previous version
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
app="$HOME/.local/opt/lyra-ide"
prev="$app.previous"
new="$app.new"
share="${XDG_DATA_HOME:-$HOME/.local/share}"
marker=".installed-by-lyra"
die() { echo "$*" >&2; exit 1; }

[ "$(id -u)" != 0 ] || die "Do not run this with sudo: it installs for your user only."
for d in "$app" "$prev" "$new"; do
	[ ! -e "$d" ] || [ -e "$d/$marker" ] || die "$d exists but was not made by this script. Nothing was changed."
done
if pgrep -u "$(id -u)" -f "^$app/lyra-ide( |$)" >/dev/null; then die "Lyra is running. Close it first."; fi

if [ "${1:-}" = --rollback ]; then
	[ -d "$prev" ] || die "There is no previous version to go back to."
	rm -rf "$new"; mv "$app" "$new"; mv "$prev" "$app"; mv "$new" "$prev"
	echo "Went back to $(cat "$app/$marker"). Run --rollback again to undo this."
	exit 0
fi

# The release download has app/ and icons/ next to this script. The source folder has a build and overlay/.
if [ -d "$here/app" ]; then default="$here/app"; icons="$here/icons"; else default="$here/VSCode-linux-x64"; icons="$here/overlay/resources/linux/icons"; fi
[ "$(uname -s)-$(uname -m)" = Linux-x86_64 ] || die "Lyra only runs on 64-bit Intel and AMD computers with Linux."
src="$(realpath -m "${1:-$default}")"
[ -x "$src/lyra-ide" ] && [ -f "$src/resources/app/product.json" ] || die "$src is not a Lyra build."
base="$(grep -oP '^\s*"version": "\K[^"]+' "$src/resources/app/package.json" | head -1 || true)"
version="$(cat "$here/lyra-version.txt") (VS Code $base)"

# Lyra must not become the default app for anything, so compare before and after.
types="inode/directory text/plain text/x-python text/javascript text/html text/css text/markdown text/x-csrc text/x-go text/rust application/json application/xml application/x-shellscript image/png"
defaults() { for t in $types; do echo "$t $(gio mime "$t" 2>/dev/null | head -1 || true)"; done; }
before="$(defaults)"

mkdir -p "$(dirname "$app")" "$HOME/.local/bin" "$share/applications"
rm -rf "$new"
cp -a "$src" "$new"
echo "$version, installed $(date +%F)" > "$new/$marker"
if [ -d "$app" ]; then rm -rf "$prev"; mv "$app" "$prev"; fi
mv "$new" "$app"

ln -sfn "$app/bin/lyra-ide" "$HOME/.local/bin/lyra-ide"
for f in "$icons"/hicolor/*/apps/lyra-ide.*; do
	d="$share/icons/hicolor/$(basename "$(dirname "$(dirname "$f")")")/apps"
	mkdir -p "$d"; cp "$f" "$d/"
done

cat > "$share/applications/lyra-ide.desktop" <<D
[Desktop Entry]
Type=Application
Name=Lyra
GenericName=Code Editor
Comment=A light code editor
Exec="$app/lyra-ide" %F
Icon=lyra-ide
StartupNotify=true
StartupWMClass=lyra-ide
Categories=TextEditor;Development;IDE;
Keywords=lyra;editor;code;
MimeType=inode/directory;text/plain;
Actions=new-empty-window;

[Desktop Action new-empty-window]
Name=New Empty Window
Exec="$app/lyra-ide" --new-window %F
Icon=lyra-ide
D
cat > "$share/applications/lyra-ide-url-handler.desktop" <<D
[Desktop Entry]
Type=Application
Name=Lyra - Link Handler
Exec="$app/lyra-ide" --open-url %U
Icon=lyra-ide
NoDisplay=true
StartupNotify=true
MimeType=x-scheme-handler/lyra-ide;
D
# These only refresh menus sooner. Not every system has them.
if command -v update-desktop-database >/dev/null; then update-desktop-database "$share/applications"; fi
[ ! -f "$share/icons/hicolor/index.theme" ] || ! command -v gtk-update-icon-cache >/dev/null || gtk-update-icon-cache -qf "$share/icons/hicolor" || true
touch "$share/icons/hicolor"

after="$(defaults)"
if [ "$before" != "$after" ]; then
	echo "WARNING: installing changed a default app:" >&2
	diff <(echo "$before") <(echo "$after") >&2 || true
fi
echo "Installed Lyra $version in $app. Start it from the apps menu or with: lyra-ide"
[ ! -d "$prev" ] || echo "The previous version is kept. To go back: ./install.sh --rollback"
if [ "$(cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns 2>/dev/null || true)" = 1 ]; then
	echo "Note: this system blocks the sandbox Lyra uses (common on Ubuntu 24.04 and newer), so Lyra may not start. See README.md, \"Known limits\"."
fi
case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) echo "Note: ~/.local/bin is not in your PATH." ;; esac
