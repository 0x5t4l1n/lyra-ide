#!/usr/bin/env python3
"""List the servers a packaged build contacts at startup and during 5 idle minutes.

usage: network.py <app folder> <label> [--ext <extensions folder to copy>] [--seconds 300]
Every process is traced with strace, so nothing depends on the app's own logs.
"""
import argparse, collections, json, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

sys.dont_write_bytecode = True
import measure as m

LOCAL = re.compile(r"^(127\.|::1$|0\.0\.0\.0|::$|::ffff:127\.)")


def strings(line):
    for s in re.findall(r'"((?:[^"\\]|\\.)*)"', line):
        yield s.encode("latin1", "replace").decode("unicode_escape", "replace").encode("latin1", "replace")


def dns_name(data):
    """The name asked for, if data is a DNS query."""
    if len(data) < 17 or data[2] & 0xF8 or data[4:6] != b"\0\1" or data[6:10] != b"\0\0\0\0":
        return None
    labels, i = [], 12
    while i < len(data) and data[i]:
        n = data[i]
        label = data[i + 1:i + 1 + n]
        if n > 63 or len(label) < n or not re.fullmatch(rb"[A-Za-z0-9_-]+", label):
            return None
        labels.append(label.decode())
        i += n + 1
    return ".".join(labels) if i < len(data) and len(labels) > 1 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("app", type=Path)
    ap.add_argument("label")
    ap.add_argument("--ext", type=Path)
    ap.add_argument("--seconds", type=int, default=300)
    a = ap.parse_args()
    binary, _ = m.find_binary(a.app.resolve())
    work = Path(tempfile.mkdtemp(prefix="lyra-net-"))
    try:
        (work / "home").mkdir()
        m.make_project(work / "project")
        if a.ext:
            shutil.copytree(a.ext, work / "ext")
        trace = work / "trace"
        args = [str(binary), *m.flags(work), str(work / "project"), str(work / "project/src/mod0.ts")]
        proc = subprocess.Popen(["strace", "-f", "-qq", "-ttt", "-s", "600", "-e", "trace=connect,sendto,sendmsg,sendmmsg",
                                 "-o", str(trace), *args], env=m.clean_env(work / "home"),
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        start = time.time()
        time.sleep(a.seconds + 20)
        alive = proc.poll() is None
        subprocess.run(["pkill", "-TERM", "-P", str(proc.pid)])
        proc.wait(timeout=60)
        names, addresses = collections.defaultdict(list), collections.defaultdict(list)
        for line in trace.open(errors="replace"):
            t = re.match(r"\d+\s+([\d.]+) ", line)
            if not t:
                continue
            at = round(float(t[1]) - start, 1)
            c = re.search(r"connect\(.*?sin6?_port=htons\((\d+)\).*?(?:inet_addr\(|inet_pton\(AF_INET6, )\"([^\"]+)\"", line)
            if c and c[1] not in ("0", "53") and not LOCAL.match(c[2]):
                addresses[f"{c[2]}:{c[1]}"].append(at)
            for s in strings(line):
                name = dns_name(s)
                if not name and b"ResolveHostname" in s:
                    q = re.search(rb'"name":"([^"]+)"', s)
                    name = q and q[1].decode()
                if name:
                    names[name.lower()].append(at)
        out = {"label": a.label, "seconds": a.seconds, "still_running_at_end": alive,
               "trace_lines": sum(1 for _ in trace.open(errors="replace")),
               "names_looked_up": {k: {"first_s": v[0], "last_s": v[-1], "count": len(v)} for k, v in names.items()},
               "addresses": {k: {"first_s": v[0], "count": len(v)} for k, v in addresses.items()}}
        (m.BENCH / "results" / f"network-{a.label}.json").write_text(json.dumps(out, indent=1) + "\n")
        print(json.dumps(out, indent=1))
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    with m.virtual_desktop():
        main()
