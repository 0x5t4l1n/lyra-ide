#!/usr/bin/env bash
# Remove Lyra from the current user's account. Asks before deleting settings.
set -euo pipefail
app="$HOME/.local/opt/lyra-ide"
share="${XDG_DATA_HOME:-$HOME/.local/share}"
marker=".installed-by-lyra"

if pgrep -u "$(id -u)" -f "^$app/lyra-ide( |$)" >/dev/null; then echo "Lyra is running. Close it first." >&2; exit 1; fi
for d in "$app" "$app.previous" "$app.new"; do
	[ -e "$d" ] || continue
	if [ -e "$d/$marker" ]; then rm -rf "$d"; echo "Removed $d"; else echo "Kept $d: it was not made by install.sh" >&2; fi
done
if [ "$(readlink "$HOME/.local/bin/lyra-ide" || true)" = "$app/bin/lyra-ide" ]; then rm "$HOME/.local/bin/lyra-ide"; fi
rm -f "$share/applications/lyra-ide.desktop" "$share/applications/lyra-ide-url-handler.desktop" "$share"/icons/hicolor/*/apps/lyra-ide.*
[ ! -d "$share/applications" ] || ! command -v update-desktop-database >/dev/null || update-desktop-database "$share/applications"
echo "Lyra is removed."

settings=()
for d in "${XDG_CONFIG_HOME:-$HOME/.config}/Lyra" "$HOME/.lyra-ide" "$HOME/.lyra-ide-shared"; do [ ! -e "$d" ] || settings+=("$d"); done
[ "${#settings[@]}" -gt 0 ] || exit 0
echo "Your settings and extensions are still here:"
du -sh "${settings[@]}"
answer=""
read -r -p "Delete them too? This cannot be undone. Type yes to delete: " answer || true
if [ "$answer" = yes ]; then rm -rf "${settings[@]}"; echo "Deleted."; else echo "Kept."; fi
