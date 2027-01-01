#!/usr/bin/env python3
"""Run the feature tests on a hidden virtual desktop.

usage: test/run.py <app folder> <new work dir> [files|run|claude|normal|edit|code|tools|dark|light ...]
The groups dark and light take screenshots instead. Default: files run claude.
"""
import os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench"))
sys.dont_write_bytecode = True
from measure import virtual_desktop

app, work, *groups = sys.argv[1:]
with virtual_desktop():
    procs = [(g, subprocess.Popen([os.environ.get("LYRA_NODE", ROOT / "node/bin/node"), ROOT / f"test/{'screenshots' if g in ('dark', 'light') else 'features'}.mjs", app, work, g],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
             for g in groups or ["files", "run", "claude"]]
    bad = 0
    for g, p in procs:
        out, _ = p.communicate(timeout=300)
        print(f"== {g}\n{out}", flush=True)
        bad |= p.returncode != 0
sys.exit(bad)
