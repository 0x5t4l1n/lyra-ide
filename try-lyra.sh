#!/bin/bash
# Open a build with a throwaway profile and show its memory every 5 seconds.
# ./try-lyra.sh [final|baseline|01-no-copilot] [folder to open]
# Memory is PSS of the whole process tree, the same measure bench/measure.py uses.
here=$(cd "$(dirname "$0")" && pwd)
mem() {
  local all=$1 next=$1 kids p
  while [ -n "$next" ]; do
    kids=""; for p in $next; do kids+=" $(pgrep -P "$p" | tr '\n' ' ')"; done
    next=$(echo $kids); all+=" $next"
  done
  for p in $all; do cat "/proc/$p/smaps_rollup" 2>/dev/null; done |
    awk '/^Pss:/{s+=$2;n++} END{printf "%d MB in %d processes\n", s/1024, n}'
}
[ "$1" = --pid ] && { mem "$2"; exit; }
build=${1:-final}; app="$here/builds/$build/code-oss"
[ -x "$app" ] || { echo "No build: $app"; exit 1; }
work=$(mktemp -d /tmp/lyra-try.XXXXXX); trap 'rm -rf "$work"' EXIT
"$app" --user-data-dir="$work/data" --extensions-dir="$work/ext" --shared-data-dir="$work/shared" \
  --password-store=basic --new-window ${2:+"$2"} >/dev/null 2>&1 &
pid=$!
echo "Opened '$build'. Wait about 1 minute for the number to settle. Close the window to stop."
while sleep 5; kill -0 $pid 2>/dev/null; do echo "$(date +%T)  $(mem $pid)"; done
