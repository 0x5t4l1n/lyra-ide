#!/usr/bin/env bash
# Apply the patches, in order, to clean source in vscode/.
# usage: patches/apply.sh [--normal | last]
#   --normal   also put back notebooks, Mermaid, PHP and automatic type downloads
#   last       stop after that patch, such as 01
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
src="$(realpath "${LYRA_SRC:-$here/../vscode}")"
last="${1:-99}"; normal=""
if [ "$last" = --normal ]; then last=99; normal=1; fi

want="${LYRA_VERSION:-$(cat "$here/../version.txt")}"
have="$(node -p 'require(process.argv[1]).version' "$(realpath "$src/package.json")")"
[ "$want" = "$have" ] || { echo "version.txt says $want but vscode/ is $have" >&2; exit 1; }
if [ -n "$(git -C "$src" status --porcelain --untracked-files=no)" ]; then
	echo "vscode/ already has changes. To go back to clean source first, run:" >&2
	echo "  git -C vscode checkout -- ." >&2
	exit 1
fi

for p in "$here"/[0-9]*.patch; do
	n="$(basename "$p")"
	[ "${n%%-*}" -le "$last" ] || break
	git -C "$src" apply "$p"
	echo "applied $n"
done

# Added and replaced files: icons and the Lyra theme extension.
if [ "$last" -ge 6 ]; then
	cp -r "$here/../overlay/." "$src/"
	echo "copied overlay"
fi

if [ -n "$normal" ]; then
	git -C "$src" apply "$here/normal.patch"
	echo "applied normal.patch"
fi
