# Source this after env.sh and before `pnpm install`: compiles the native parts with the toolchain
# Microsoft uses, so that Lyra also runs on older Linux systems (glibc 2.28 and newer).
# Without it the native parts need a glibc as new as the one on the computer that built them.
lyra_toolchain() {
	local src name sum dir file
	src="$(realpath "${LYRA_SRC:-$LYRA_ROOT/vscode}")"
	name="x86_64-linux-gnu-glibc-2.28-gcc-10.5.0"
	sum="$(awk -v n="$name.tar.gz" '$2 == n { print $1 }' "$src/build/checksums/vscode-sysroot.txt")"
	[ -n "$sum" ] || { echo "No checksum for $name in this VS Code version" >&2; return 1; }
	dir="$XDG_CACHE_HOME/toolchain-${sum:0:12}"
	if [ ! -e "$dir/.complete" ]; then
		local tag
		tag="$(grep -oP "const version = '\K[^']+" "$src/build/linux/debian/install-sysroot.ts" | head -1)"
		file="$XDG_CACHE_HOME/$name-${sum:0:12}.tar.gz"
		mkdir -p "$dir"
		curl -fL --no-progress-meter --retry 5 -C - -o "$file" \
			"https://github.com/microsoft/vscode-linux-build-agent/releases/download/v$tag/$name.tar.gz" || return 1
		echo "$sum  $file" | sha256sum -c --quiet - || { rm -f "$file"; return 1; }
		tar xzf "$file" -C "$dir" || return 1
		rm -f "$file"; touch "$dir/.complete"
	fi
	local t="$dir/x86_64-linux-gnu" root="$dir/x86_64-linux-gnu/x86_64-linux-gnu/sysroot"
	export CC="$t/bin/x86_64-linux-gnu-gcc" CXX="$t/bin/x86_64-linux-gnu-g++"
	export CXXFLAGS="--sysroot=$root" CFLAGS="--sysroot=$root"
	export LDFLAGS="--sysroot=$root -L$root/usr/lib/x86_64-linux-gnu -L$root/lib/x86_64-linux-gnu"
	# Native parts compiled earlier without this toolchain must not be reused.
	export pnpm_config_side_effects_cache=false
}
lyra_toolchain
