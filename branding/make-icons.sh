#!/usr/bin/env bash
# Make every icon from the SVG files in branding/. Needs rsvg-convert and ImageMagick.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
out="$here/../overlay"
linux="$out/resources/linux"
editor="$out/src/vs/workbench/browser/parts/editor/media"
mkdir -p "$linux/rpm" "$editor"

for s in 16 22 24 32 48 64 128 256 512; do
	d="$linux/icons/hicolor/${s}x$s/apps"; mkdir -p "$d"
	src="$here/logo.svg"; [ "$s" -gt 32 ] || src="$here/logo-small.svg"
	rsvg-convert -w "$s" -h "$s" "$src" -o "$d/lyra-ide.png"
done
mkdir -p "$linux/icons/hicolor/scalable/apps"
cp "$here/logo.svg" "$linux/icons/hicolor/scalable/apps/lyra-ide.svg"
rsvg-convert -w 1024 -h 1024 "$here/logo.svg" -o "$linux/code.png"
magick "$linux/icons/hicolor/64x64/apps/lyra-ide.png" -colors 16 "$linux/rpm/code.xpm"

# title bar, 16 px
cp "$here/logo-small.svg" "$out/src/vs/workbench/browser/media/code-icon.svg"
# empty editor page: the symbol alone, kept quiet
quiet() { sed "s/<svg /<svg width=\"260\" height=\"260\" opacity=\"$2\" /" "$here/$1" > "$editor/$3"; }
quiet symbol-white.svg .16 letterpress-dark.svg
quiet symbol-white.svg .5 letterpress-hcDark.svg
quiet symbol-black.svg .12 letterpress-light.svg
quiet symbol-black.svg .5 letterpress-hcLight.svg
