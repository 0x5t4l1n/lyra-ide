# Source this before building: uses the project's own Node and keeps caches inside ./node/.
LYRA_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PATH="$LYRA_ROOT/node/bin:$PATH"
export XDG_CACHE_HOME="$LYRA_ROOT/node/.cache"
export npm_config_cache="$XDG_CACHE_HOME/npm"
export pnpm_config_store_dir="$LYRA_ROOT/node/.pnpm-store"
