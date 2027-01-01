#!/usr/bin/env python3
"""Compare builds fairly by taking turns: one run of each, then the next round.

usage: compare.py <name> <label>=<app folder> ... [--runs 5]

Every run measures, each in its own launch:
  start time of an empty window
  memory and idle CPU of an empty window
  memory and idle CPU of a small project with a JavaScript, a PHP and a Markdown file open
Results go to bench/results/<name>.json. Progress is saved after every round.
"""
import argparse, json, shutil, statistics, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
import measure as m

FILES = {
    "main.js": "const fs = require('fs');\nfunction area(width, height) {\n\treturn width * height;\n}\nconsole.log(area(3, 4), fs.existsSync('x'));\n",
    "page.php": "<?php\nfunction greet(string $name): string {\n\treturn strtoupper($name);\n}\necho greet('lyra');\n",
    "notes.md": "# Notes\n\nSome *text* and a list:\n\n- one\n- two\n\n```mermaid\ngraph TD; A-->B;\n```\n",
}


def new_profile():
    work = Path(tempfile.mkdtemp(prefix="lyra-bench-"))
    (work / "home").mkdir()
    (work / "small").mkdir()
    for name, text in FILES.items():
        (work / "small" / name).write_text(text)
    git = ["git", "-c", "user.name=bench", "-c", "user.email=bench@localhost", "-C", str(work / "small")]
    for args in (["init", "-q", "-b", "main"], ["add", "."], ["commit", "-qm", "init"]):
        subprocess.run(git + args, check=True)
    return work


def one_run(binary, work):
    small = work / "small"
    opened = [str(small), *(str(small / f) for f in FILES)]
    ms, _ = m.start_time(binary, work, [])
    r = {"start_ms": ms}
    for scene, paths in (("empty", []), ("project", opened)):
        procs, cpu = m.idle(binary, work, paths)
        r[f"{scene}_mb"] = round(sum(p["pss_mb"] for p in procs), 1)
        r[f"{scene}_cpu"] = round(cpu, 2)
        r[f"{scene}_processes"] = procs
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("builds", nargs="+")
    ap.add_argument("--runs", type=int, default=5)
    a = ap.parse_args()
    builds = {k: Path(v).resolve() for k, v in (b.split("=", 1) for b in a.builds)}
    size = {k: int(subprocess.run(["du", "-sm", str(v)], capture_output=True, text=True, check=True).stdout.split()[0])
            for k, v in builds.items()}
    profiles = {k: new_profile() for k in builds}
    results = {k: [] for k in builds}
    try:
        for k, app in builds.items():
            m.start_time(m.find_binary(app)[0], profiles[k], [])  # warm-up, not counted
        for i in range(a.runs):
            for k, app in builds.items():
                results[k].append(one_run(m.find_binary(app)[0], profiles[k]))
                print(f"round {i + 1} {k}:", {x: y for x, y in results[k][-1].items() if "processes" not in x}, flush=True)
            keys = [x for x in results[k][0] if "processes" not in x]
            out = {k: {"disk_mb": size[k], "median": {x: round(statistics.median(r[x] for r in rs), 2) for x in keys},
                       "min": {x: min(r[x] for r in rs) for x in keys}, "max": {x: max(r[x] for r in rs) for x in keys}, "runs": rs}
                   for k, rs in results.items()}
            text = json.dumps(out, indent=1)
            for w in profiles.values():
                text = text.replace(str(w), "<work>")
            (m.BENCH / "results" / f"{a.name}.json").write_text(text + "\n")
        for k in out:
            print(k, "disk", size[k], "MB", out[k]["median"])
    finally:
        for w in profiles.values():
            shutil.rmtree(w, ignore_errors=True)


if __name__ == "__main__":
    with m.virtual_desktop():
        main()
