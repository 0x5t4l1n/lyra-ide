#!/usr/bin/env python3
"""Measure one packaged build: start time, memory (summed PSS) and idle CPU.

usage: measure.py <app folder> <label> [--runs 5] [--vsix file.vsix]

Uses a throwaway HOME and profile, never your own, and a private virtual desktop:
on the real one, a window that covers the editor pauses its start timer. One warm-up launch is
discarded, then every run does two launches on the same profile:
  1. start time, from the editor's own timer (it quits by itself)
  2. 45 s to settle, then PSS of every process, then CPU over 30 s
Results go to bench/results/<label>.json.
"""
import argparse, contextlib, json, os, shutil, signal, statistics, subprocess, sys, tempfile, time
from pathlib import Path

BENCH = Path(__file__).resolve().parent
# Memory drops by about 370 MB 30 to 40 s after launch in the unchanged build, then stays flat.
SETTLE, CPU_WINDOW = 45, 30


def make_project(path):
    """The same small TypeScript + Git project for every build."""
    (path / "src").mkdir(parents=True)
    for i in range(200):
        (path / "src" / f"mod{i}.ts").write_text(
            "".join(f"export function f{i}_{j}(a: number): number {{ return a + {j}; }}\n" for j in range(50)))
    (path / "README.md").write_text("# Test project\n")
    (path / "package.json").write_text('{"name":"bench","version":"1.0.0"}\n')
    (path / "tsconfig.json").write_text('{"compilerOptions":{"strict":true},"include":["src"]}\n')
    git = ["git", "-c", "user.name=bench", "-c", "user.email=bench@localhost", "-C", str(path)]
    for args in (["init", "-q", "-b", "main"], ["add", "."], ["commit", "-qm", "init"]):
        subprocess.run(git + args, check=True)


@contextlib.contextmanager
def virtual_desktop():
    """A headless GNOME Shell on its own D-Bus, so other windows cannot interfere."""
    base = Path(tempfile.mkdtemp(prefix="lyra-desktop-"))
    (base / "home").mkdir()
    (base / "run").mkdir(mode=0o700)
    env = {"PATH": "/usr/bin", "HOME": str(base / "home"), "XDG_RUNTIME_DIR": str(base / "run"), "LANG": "C.UTF-8",
           "XDG_SESSION_TYPE": "wayland", "XDG_CURRENT_DESKTOP": "GNOME", "GSETTINGS_BACKEND": "memory"}
    with open(base / "log", "wb") as log:
        proc = subprocess.Popen(["dbus-run-session", "--", "gnome-shell", "--headless", "--virtual-monitor", "1600x1000",
                                 "--wayland-display", "lyra-0"], env=env, stdout=log, stderr=log, start_new_session=True)
    try:
        for _ in range(60):
            if (base / "run/lyra-0").exists():
                break
            time.sleep(0.5)
        else:
            raise RuntimeError("the virtual desktop did not start:\n" + (base / "log").read_text()[-2000:])
        time.sleep(5)
        os.environ.update(XDG_RUNTIME_DIR=str(base / "run"), WAYLAND_DISPLAY="lyra-0", XDG_SESSION_TYPE="wayland",
                          DBUS_SESSION_BUS_ADDRESS="disabled:")
        os.environ.pop("DISPLAY", None)
        yield
    finally:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=20)
        # gnome-shell sometimes outlives dbus-run-session; its environment tells which one is ours.
        mine = f"XDG_RUNTIME_DIR={base}/run".encode()
        for d in Path("/proc").iterdir():
            with contextlib.suppress(OSError):
                if d.name.isdigit() and mine in (d / "environ").read_bytes().split(b"\0"):
                    os.kill(int(d.name), signal.SIGTERM)
        shutil.rmtree(base, ignore_errors=True)


def find_binary(app):
    product = json.loads((app / "resources/app/product.json").read_text())
    return app / product["applicationName"], app / "bin" / product["applicationName"]


def clean_env(home):
    keep = ("PATH", "LANG", "DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY", "XDG_RUNTIME_DIR",
            "XDG_SESSION_TYPE", "XDG_CURRENT_DESKTOP", "DBUS_SESSION_BUS_ADDRESS")
    env = {k: os.environ[k] for k in keep if k in os.environ}
    return env | {"HOME": str(home), "SHELL": "/bin/bash"}


def flags(work):
    return [f"--user-data-dir={work}/data", f"--extensions-dir={work}/ext", f"--shared-data-dir={work}/shared",
            "--password-store=basic", "--disable-workspace-trust", "--skip-release-notes"]


class App:
    """The running editor. Its processes are found by executable path or by the
    throwaway HOME, because Electron moves itself out of any systemd scope."""

    def __init__(self, binary, work, extra=(), paths=None):
        self.app_dir, self.home = f"{binary.parent}/", f"HOME={work}/home".encode()
        self.log = open(work / "app.log", "ab")
        if paths is None:
            paths = [str(work / "project"), str(work / "project/src/mod0.ts")]
        window = [] if paths else ["--new-window"]
        self.proc = subprocess.Popen([str(binary), *flags(work), *extra, *window, *paths],
                                     env=clean_env(work / "home"), stdout=self.log, stderr=self.log)

    def pids(self):
        found = []
        for d in Path("/proc").iterdir():
            if not d.name.isdigit():
                continue
            try:
                if os.readlink(d / "exe").startswith(self.app_dir) or self.home in (d / "environ").read_bytes().split(b"\0"):
                    found.append(int(d.name))
            except OSError:
                pass  # gone, or another user's process
        return found

    def memory(self):
        procs = []
        for pid in self.pids():
            try:
                cmd = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()
                text = Path(f"/proc/{pid}/smaps_rollup").read_text()
            except (ProcessLookupError, FileNotFoundError):
                continue
            pss = next(int(l.split()[1]) for l in text.splitlines() if l.startswith("Pss:"))
            procs.append({"pid": pid, "pss_mb": round(pss / 1024, 1), "cmd": cmd[:220]})
        if self.proc.pid not in [p["pid"] for p in procs]:
            raise RuntimeError("the main process was not counted; the total would be wrong")
        return procs

    def cpu_seconds(self):
        """CPU time per process, including children it has already reaped."""
        out = {}
        for pid in self.pids():
            try:
                f = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
                out[pid] = sum(map(int, f[11:15])) / os.sysconf("SC_CLK_TCK")
            except OSError:
                pass
        return out

    def stop(self):
        """Ask the main process to quit. Killing its helpers first makes Electron crash."""
        try:
            if self.proc.poll() is None:
                self.proc.send_signal(signal.SIGTERM)
                self.proc.wait(timeout=20)
            for _ in range(20):
                if not self.pids():
                    return
                time.sleep(0.5)
        except subprocess.TimeoutExpired:
            pass
        finally:
            for pid in self.pids():
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            self.log.close()
            time.sleep(2)
            if self.proc.poll() not in (0, None, -signal.SIGTERM):
                print(f"warning: the editor ended with code {self.proc.returncode}", flush=True)


def start_time(binary, work, paths=None):
    out = work / "timer.txt"
    out.unlink(missing_ok=True)
    app = App(binary, work, [f"--prof-append-timers={out}"], paths)
    try:
        app.proc.wait(timeout=60)  # normally about 25 s
    except subprocess.TimeoutExpired:
        saved = BENCH / "results" / f"hang-{time.time_ns()}"
        shutil.copytree(work / "data/logs", saved)
        raise RuntimeError(f"no start time after 60 s; logs saved in {saved}")
    finally:
        app.stop()
    fields = out.read_text().strip().split("\t")
    return int(fields[0]), fields[4]


def idle(binary, work, paths=None):
    app = App(binary, work, paths=paths)
    try:
        time.sleep(SETTLE)
        procs = app.memory()
        before, t0 = app.cpu_seconds(), time.monotonic()
        time.sleep(CPU_WINDOW)
        after = app.cpu_seconds()
        cpu = sum(s - before.get(pid, 0) for pid, s in after.items()) / (time.monotonic() - t0) * 100
    finally:
        app.stop()
    return procs, cpu


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("app", type=Path)
    ap.add_argument("label")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--vsix", type=Path)
    a = ap.parse_args()
    binary, cli = find_binary(a.app.resolve())
    work = Path(tempfile.mkdtemp(prefix="lyra-bench-"))
    try:
        (work / "home").mkdir()
        make_project(work / "project")
        if a.vsix:
            subprocess.run([str(cli), *flags(work)[:3], "--install-extension", str(a.vsix.resolve())],
                           env=clean_env(work / "home"), check=True)
        print("warm-up:", start_time(binary, work), flush=True)
        runs = []
        for i in range(a.runs):
            ms, standard = start_time(binary, work)
            procs, cpu = idle(binary, work)
            runs.append({"start_ms": ms, "start_kind": standard, "pss_mb": round(sum(p["pss_mb"] for p in procs), 1),
                         "idle_cpu_percent_of_one_core": round(cpu, 2), "process_count": len(procs), "processes": procs})
            print(f"run {i + 1}:", {k: v for k, v in runs[-1].items() if k != "processes"}, flush=True)
        keys = ("start_ms", "pss_mb", "idle_cpu_percent_of_one_core", "process_count")
        result = {"label": a.label, "app": a.app.name, "with_extension": a.vsix.name if a.vsix else None,
                  "median": {k: statistics.median(r[k] for r in runs) for k in keys},
                  "min": {k: min(r[k] for r in runs) for k in keys},
                  "max": {k: max(r[k] for r in runs) for k in keys}, "runs": runs}
        text = json.dumps(result, indent=1).replace(str(work), "<work>")
        (BENCH / "results").mkdir(exist_ok=True)
        (BENCH / "results" / f"{a.label}.json").write_text(text + "\n")
        print("median:", result["median"])
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    with virtual_desktop():
        main()
