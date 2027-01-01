#!/usr/bin/env python3
"""Test install.sh, the menu entry, links, rollback and uninstall.sh in a throwaway home folder.

usage: test/install.py <app folder or unpacked release>
The home folder is made in builds/, so that the copies take no extra space on btrfs.
"""
import os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench"))
sys.dont_write_bytecode = True
from measure import virtual_desktop

build = Path(sys.argv[1]).resolve()
# An unpacked release brings its own scripts and knows where its app is.
release = (build / "install.sh").exists()
scripts, args = (build, []) if release else (ROOT, [build])
home = Path(tempfile.mkdtemp(prefix="home-test-", dir=ROOT / "builds"))
app, share = home / ".local/opt/lyra-ide", home / ".local/share"
failed = 0


def env():
    keep = {k: os.environ[k] for k in ("WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "XDG_SESSION_TYPE", "DBUS_SESSION_BUS_ADDRESS") if k in os.environ}
    return keep | {"PATH": f"{home}/.local/bin:/usr/bin", "HOME": str(home), "LANG": "C.UTF-8", "SHELL": "/bin/bash"}


def run(*args, text=None):
    r = subprocess.run([str(a) for a in args], env=env(), input=text, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr


def check(name, ok, info=""):
    global failed
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {'' if ok else str(info)[-400:]}", flush=True)


def wait(test, seconds=25):
    end = time.time() + seconds
    while time.time() < end:
        if test():
            return True
        time.sleep(0.5)
    return False


def main_pid():
    return subprocess.run(["pgrep", "-f", f"^{app}/lyra-ide( |$)"], capture_output=True, text=True).stdout.split()[:1]


try:
    # A new account has no default apps, and then any new editor becomes one. Set them, as on a real account.
    (home / ".config").mkdir()
    (home / ".config/mimeapps.list").write_text("[Default Applications]\ntext/plain=org.gnome.TextEditor.desktop;libreoffice-writer.desktop;\ninode/directory=org.gnome.Nautilus.desktop;\n")
    code, out = run(scripts / "install.sh", *args)
    check("first install", code == 0 and "WARNING" not in out and run("lyra-ide", "--version")[0] == 0, out)
    (app / ".installed-by-lyra").write_text("first\n")
    code, out = run(scripts / "install.sh", *args)
    previous = home / ".local/opt/lyra-ide.previous/.installed-by-lyra"
    check("update keeps the previous version", code == 0 and previous.read_text() == "first\n", out)
    code, out = run(scripts / "install.sh", "--rollback")
    check("rollback", code == 0 and (app / ".installed-by-lyra").read_text() == "first\n" and run("lyra-ide", "--version")[0] == 0, out)

    with virtual_desktop():
        project = home / "my project"  # with a space
        project.mkdir()
        (project / "one.txt").write_text("1\n2\n3\n")
        (project / "two.txt").write_text("1\n2\n3\n")
        log = open(home / "wayland.log", "wb")
        seen = lambda: (home / "wayland.log").read_text(errors="replace")

        def launch(*args):
            subprocess.Popen([str(a) for a in args], env=env() | {"WAYLAND_DEBUG": "1"}, stdout=log, stderr=log)

        launch("gio", "launch", share / "applications/lyra-ide.desktop")
        check("menu entry starts Lyra from closed", wait(lambda: re.search(r'set_title\("[^"]*Lyra"\)', seen())), seen())
        check("dock name matches the menu entry", 'set_app_id("lyra-ide")' in seen())
        time.sleep(4)
        mine = subprocess.run(["pgrep", "-f", f"^{app}/lyra-ide --type=renderer"], capture_output=True, text=True).stdout.split()
        sandboxed = bool(mine) and all("Seccomp:\t2" in Path(f"/proc/{p}/status").read_text() and os.readlink(f"/proc/{p}/ns/user") != os.readlink("/proc/self/ns/user") for p in mine)
        off = subprocess.run(["pgrep", "-f", f"^{app}/lyra-ide.* --no-sandbox( |$)"], capture_output=True, text=True).stdout
        check("the sandbox works without sudo", sandboxed and not off and (app / "chrome-sandbox").stat().st_uid == os.getuid(), (mine, off))
        launch("gio", "launch", share / "applications/lyra-ide.desktop", project)
        check("open a folder with Lyra", wait(lambda: 'set_title("my project - Lyra")' in seen()), re.findall(r'set_title\("[^"]*"\)', seen()))
        launch("gio", "launch", share / "applications/lyra-ide.desktop", project / "one.txt")
        check("open a file with Lyra", wait(lambda: re.search(r'set_title\("[^"]*one\.txt[^"]*Lyra"\)', seen())), re.findall(r'set_title\("[^"]*"\)', seen()))
        launch("lyra-ide", project / "two.txt")
        check("lyra-ide command opens a file", wait(lambda: re.search(r'set_title\("[^"]*two\.txt[^"]*Lyra"\)', seen())), re.findall(r'set_title\("[^"]*"\)', seen()))
        code, out = run("gio", "mime", "x-scheme-handler/lyra-ide")
        check("lyra-ide:// links belong to Lyra", "lyra-ide-url-handler.desktop" in out.splitlines()[0], out)
        code, out = run(scripts / "install.sh", *args)
        check("install refuses while Lyra is open", code != 0 and "running" in out, out)
        code, out = run(scripts / "uninstall.sh", text="yes\n")
        check("uninstall refuses while Lyra is open", code != 0 and app.exists(), out)
        os.kill(int(main_pid()[0]), 15)
        check("closes cleanly", wait(lambda: not main_pid(), 20))
        cores = subprocess.run(["coredumpctl", "list", "--no-pager", "--no-legend", str(app / "lyra-ide")], capture_output=True, text=True).stdout
        check("no crash recorded", not cores.strip(), cores)
        before = len(seen())
        launch("gio", "open", f"lyra-ide://file{project}/one.txt".replace(" ", "%20"))
        # Lyra asks before it opens a file from a link, so a window reacting is what can be seen from outside.
        got = wait(lambda: re.search("url|link", "\n".join(p.read_text(errors="replace") for p in (home / ".config/Lyra/logs").glob("*/main.log")), re.I) or "one.txt" in seen()[before:], 12)
        check("a lyra-ide:// link reaches Lyra", got)
        # The question on screen blocks a normal quit, so end this one by force.
        subprocess.run(["pkill", "-KILL", "-f", f"^{app}/"])
        wait(lambda: not main_pid(), 10)

    settings = home / ".config/Lyra"
    code, out = run(scripts / "uninstall.sh", text="no\n")
    left = [p for p in share.rglob("lyra-ide*")] + [p for p in (app, home / ".local/opt/lyra-ide.previous", home / ".local/bin/lyra-ide") if os.path.lexists(p)]
    check("uninstall removes the app and keeps settings", code == 0 and not left and settings.exists(), (out, left))
    code, out = run(scripts / "uninstall.sh", text="yes\n")
    check("uninstall deletes settings after yes", code == 0 and not settings.exists() and not (home / ".lyra-ide").exists(), out)
    app.mkdir(parents=True)
    (app / "mine.txt").write_text("x")
    code, out = run(scripts / "install.sh", *args)
    code2, _ = run(scripts / "uninstall.sh", text="yes\n")
    check("never touches a folder it did not make", code != 0 and (app / "mine.txt").exists(), out)
finally:
    for pid in main_pid():
        os.kill(int(pid), 15)
        time.sleep(3)
    shutil.rmtree(home, ignore_errors=True)
sys.exit(failed > 0)
