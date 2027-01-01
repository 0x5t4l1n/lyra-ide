#!/usr/bin/env bash
# Build and test Lyra on a new VS Code version. Never installs anything.
# usage: ./update.sh 1.152.0
# Works in separate folders and replaces vscode/ and version.txt only if every step passes.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here"
step="starting"
die() { echo "$*" >&2; exit 1; }
trap 'code=$?; [ $code = 0 ] || echo "STOPPED while $step. Nothing was installed, and your current vscode/ and version.txt are unchanged." >&2' EXIT

version="${1:-}"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "usage: ./update.sh <VS Code version, such as 1.152.0>"
[ "$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)" -ge 10 ] || die "Less than 10 GB of RAM is free. Close some apps and try again."
src="$here/vscode.new"; out="$here/builds/lyra-$version"; log="$here/build-logs/update-$version.log"
[ ! -e "$src" ] || die "$src is left from an earlier run. Look at it, then delete it: rm -rf vscode.new"
[ ! -e "$out" ] || die "$out already exists. Delete or rename it first."
[ ! -e "$here/VSCode-linux-x64" ] || die "VSCode-linux-x64/ exists and the build would overwrite it. Move it away first."
mkdir -p build-logs builds
: > "$log"
echo "Log: $log"

step="downloading VS Code $version"; echo "1/6 $step"
git clone -q --depth 1 --branch "$version" https://github.com/microsoft/vscode "$src" 2>>"$log"

step="applying the patches"; echo "2/6 $step"
LYRA_SRC="$src" LYRA_VERSION="$version" patches/apply.sh --normal

step="getting the right Node and pnpm"; echo "3/6 $step"
source env.sh
node_version="$(tr -d 'v \n' < "$src/.nvmrc")"
if [ "$(node -v)" != "v$node_version" ]; then
	node_dir="$here/node-$node_version"
	if [ ! -x "$node_dir/bin/node" ]; then
		tmp="$(mktemp -d)"; f="node-v$node_version-linux-x64.tar.xz"
		curl -sfL "https://nodejs.org/dist/v$node_version/$f" -o "$tmp/$f"
		curl -sfL "https://nodejs.org/dist/v$node_version/SHASUMS256.txt" -o "$tmp/SHASUMS256.txt"
		(cd "$tmp" && grep " $f\$" SHASUMS256.txt | sha256sum -c -) >>"$log"
		mkdir -p "$node_dir"; tar xJf "$tmp/$f" --strip-components=1 -C "$node_dir"; rm -rf "$tmp"
	fi
	export PATH="$node_dir/bin:$PATH"
fi
pnpm_version="$(node -p 'require(process.argv[1]).packageManager.match(/^pnpm@([0-9.]+)/)[1]' "$src/package.json")"
if [ "$(pnpm -v 2>/dev/null || true)" != "$pnpm_version" ]; then npm install -g --prefix "$(dirname "$(dirname "$(command -v node)")")" "pnpm@$pnpm_version" >>"$log" 2>&1; fi

step="getting the compiler"; echo "4/6 getting the compiler and the dependencies"
export LYRA_SRC="$src"
source toolchain.sh >>"$log" 2>&1
step="installing the dependencies"
(cd "$src" && pnpm install --frozen-lockfile) >>"$log" 2>&1

step="building"; echo "5/6 $step"
(cd "$src" && pnpm run gulp vscode-linux-x64-min) >>"$log" 2>&1
mv "$here/VSCode-linux-x64" "$out"

step="testing"; echo "6/6 $step"
work="$(mktemp -d)"
# Two rounds, so that not every window is open at once.
for groups in "files run claude normal" "edit code tools"; do
	LYRA_SRC="$src" LYRA_NODE="$(command -v node)" test/run.py "$out" "$work" $groups 2>&1 | tee -a "$log"
done
rm -rf "$work"

step="finishing"
if [ -d vscode ]; then rm -rf vscode.old; mv vscode vscode.old; fi
mv "$src" vscode
echo "$version" > version.txt
if [ -n "${node_dir:-}" ]; then rm -rf node.old; mv node node.old; mv "$node_dir" node; cp -rn node.old/.pnpm-store node/ 2>/dev/null || true; fi
echo "Lyra on VS Code $version is built and passed all tests: $out"
echo "To install it:  ./install.sh builds/lyra-$version"
echo "The old source is in vscode.old/. Delete it when you no longer need it."
