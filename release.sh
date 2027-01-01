#!/usr/bin/env bash
# Pack a tested build for a release. Does not upload anything.
# usage: ./release.sh <app folder>     writes dist/lyra-ide-<version>-linux-x64.tar.gz and dist/SHA256SUMS
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; cd "$here"
app="$(realpath "${1:?usage: ./release.sh <app folder>}")"
version="$(cat lyra-version.txt)"; name="lyra-ide-$version-linux-x64"
die() { echo "$*" >&2; exit 1; }
[ -x "$app/lyra-ide" ] || die "$app is not a Lyra build"

# Refuse what must not be passed on, or would give away who built it.
[ -z "$(find "$app" -name '*.[jc]s.map' -print -quit)" ] || die "The build contains source maps."
for p in @vscode/copilot-api @microsoft/copilot-sdk; do
	if [ -n "$(find "$app" -path "*$p*" -print -quit)" ] || grep -qa "\"${p#*/}\":{\"files\"" "$app/resources/app/node_modules.asar"; then die "The build contains $p."; fi
done
found="$(find "$app" \( -iname '*claude-code*' -o -name '.claude*' \) -print -quit)"; [ -z "$found" ] || die "The build contains $found."
found="$(grep -rlaF -e "$HOME" -e "$(git config user.email || echo "$HOME")" "$app" | head -3 || true)"; [ -z "$found" ] || die "Your home path or e-mail is in: $found"
for f in LICENSES.chromium.html resources/app/LICENSE.txt resources/app/ThirdPartyNotices.txt resources/app/licenses/extra-notices.txt; do [ -s "$app/$f" ] || die "Missing licence file: $f"; done

rm -rf dist; mkdir -p "dist/$name/icons"
cp -a --reflink=auto "$app" "dist/$name/app"
cp -r overlay/resources/linux/icons/hicolor "dist/$name/icons/"
cp install.sh uninstall.sh lyra-version.txt README.md LICENSE LICENSE-vscode.txt "dist/$name/"
# Owner 0 and sorted names: nothing about this computer's account goes in the archive.
tar -C dist --sort=name --owner=0 --group=0 --numeric-owner -cf - "$name" | gzip -9 > "dist/$name.tar.gz"
rm -rf "dist/$name"
(cd dist && sha256sum "$name.tar.gz" > SHA256SUMS)
ls -l dist; cat dist/SHA256SUMS
