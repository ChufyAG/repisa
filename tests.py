#!/usr/bin/env python3
"""Tests of icloud-folders without an Apple account: ./tests.py

The home folder is a temporary one and the cloud is a local folder. rclone is the real one, except in
“config reconnect”, the only step that talks to Apple: there a code is asked and the settings are made to
point to that folder. The keyring, systemd and the desktop are small scripts. Needs FUSE.
"""
import hashlib, os, pty, re, select, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RCLONE = shutil.which("rclone") or str(Path.home() / ".local/bin/rclone")
PASSWORD = "test-secret-7319"
failures = []


def check(what, good, extra=""):
    print(("ok    " if good else "FAIL  ") + what + (f"  ({extra})" if extra else ""), flush=True)
    if not good:
        failures.append(what)


def wait(what, limit, step=0.2):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        try:
            if what():
                return True
        except OSError:
            pass
        time.sleep(step)
    return False


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Home:
    def __init__(self, name):
        self.t = Path(tempfile.mkdtemp(prefix=f"icloud-folders-{name}-"))
        self.cloud, self.config = self.t / "cloud", self.t / ".config/icloud-folders"
        self.seen = 0
        for d in ("cloud", "bin", "run", "keys"):
            (self.t / d).mkdir(parents=True)
        self.script("rclone", f'''case "$1 $2" in
"config reconnect")
  f=$5; ps -eo args | grep -v grep | grep -c "{PASSWORD}" > "{self.t}/in-ps"
  printf "config_2fa> "; read c; [ "$c" = 123456 ] || exit 1
  "{RCLONE}" config encryption remove --config "$f" >/dev/null 2>&1
  sed -i 's#^type = .*#type = alias\\nremote = {self.cloud}\\ntrust_token = token#' "$f"
  exec "{RCLONE}" config encryption set --config "$f" ;;
esac
exec "{RCLONE}" "$@"''')
        self.script("secret-tool", f'''f="{self.t}/keys/key"
case $1 in store) cat > "$f";; lookup) [ -f "$f" ] && cat "$f";; clear) rm -f "$f";; esac''')
        for n in ("systemctl", "xdg-open", "notify-send", "xdg-terminal-exec"):
            self.script(n, f'echo "{n} $*" >> "{self.t}/calls"')
        clean = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "LC_", "RCLONE_"))}
        self.env = clean | {"HOME": str(self.t), "XDG_RUNTIME_DIR": str(self.t / "run"), "LANG": "C.UTF-8",
                            "PATH": f"{self.t}/bin:{os.environ['PATH']}"}

    def script(self, name, text):
        path = self.t / "bin" / name
        path.write_text("#!/bin/sh\n" + text + "\n")
        path.chmod(0o755)

    def calls(self):
        f = self.t / "calls"
        return f.read_text() if f.exists() else ""

    def type(self, args, answers, limit=60):
        """Run “icloud-folders args” in a false terminal and answer each question."""
        pid, fd = pty.fork()
        if pid == 0:
            os.execve(HERE / "icloud-folders", ["icloud-folders", *args], self.env)
        out, end, left, seen = "", time.monotonic() + limit, list(answers), 0
        while time.monotonic() < end:
            if select.select([fd], [], [], 0.2)[0]:
                try:
                    piece = os.read(fd, 65536)
                except OSError:
                    break
                if not piece:
                    break
                out += piece.decode(errors="replace")
            if left and left[0][0] in out[seen:]:
                seen = len(out)
                time.sleep(0.15)
                os.write(fd, (left.pop(0)[1] + "\n").encode())
        os.close(fd)
        return out, os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])

    def mount(self, service="drive"):
        with open(self.t / f"log-{service}", "a") as log:
            return subprocess.Popen([HERE / "icloud-folders", "mount", service], env=self.env, stdout=log, stderr=log)

    def close(self):
        for c in ("iCloud Drive", "iCloud Photos"):
            subprocess.run(["fusermount3", "-uzq", self.t / c], stderr=subprocess.DEVNULL)
        shutil.rmtree(self.t, ignore_errors=True)


SIGN_IN = [("Apple Account (the email)", "me@example.com"), ("Password", PASSWORD), ("config_2fa>", "123456"),
           ("Enter to close", "")]


def whole():
    """Install, sign in, copy both ways, stop halfway, sign in again, sign out and uninstall."""
    c = Home("whole")
    try:
        (c.cloud / "From iPhone").mkdir()
        (c.cloud / "From iPhone/Año nuevo.txt").write_text("ñandú")
        (c.cloud / "From iPhone/photo.bin").write_bytes(os.urandom(5 << 20))
        out, code = c.type(["sign-in"], SIGN_IN)
        check("sign-in ends well", code == 0 and "fine, 1 items" in out, out.strip()[-300:] if code else "")
        installed = [".local/bin/icloud-folders", ".config/systemd/user/icloud-folders@.service",
                     ".local/share/applications/icloud-folders.desktop"]
        check("sign-in installs what is missing", all((c.t / f).exists() for f in installed))
        check("the password is not on screen nor in the process list",
              PASSWORD not in out and (c.t / "in-ps").read_text().strip() == "0")
        confs = [c.config / "drive.conf", c.config / "photos.conf"]
        check("what is saved is encrypted and only yours", all(
            "RCLONE_ENCRYPT_V" in f.read_text() and f.stat().st_mode & 0o777 == 0o600 for f in confs)
            and not [*(c.t / "run").iterdir()])
        check("both folders are turned on and iCloud Drive opens",
              "enable --now icloud-folders@drive icloud-folders@photos" in c.calls() and "xdg-open" in c.calls())

        p, d = c.mount(), c.t / "iCloud Drive"
        check("the folder shows what is in the cloud",
              wait(lambda: (d / "From iPhone/Año nuevo.txt").read_text() == "ñandú", 30))
        o = c.t / "desktop"
        (o / "Fotos de Reyes/más").mkdir(parents=True)
        (o / "Fotos de Reyes/más/canción ñ.txt").write_text("hola")
        (o / "big.bin").write_bytes(os.urandom(200 << 20))
        shutil.copytree(o / "Fotos de Reyes", d / "Fotos de Reyes")
        shutil.copy(o / "big.bin", d / "big.bin")
        check("to iCloud: a folder with accents and a 200 MB file", wait(
            lambda: digest(c.cloud / "big.bin") == digest(o / "big.bin")
            and (c.cloud / "Fotos de Reyes/más/canción ñ.txt").read_text() == "hola", 45))
        shutil.copy(d / "From iPhone/photo.bin", o / "photo.bin")
        check("from iCloud", digest(o / "photo.bin") == digest(c.cloud / "From iPhone/photo.bin"))
        (d / "big.bin").rename(d / "From iPhone/moved.bin")
        shutil.rmtree(d / "Fotos de Reyes")
        check("moving and deleting reach the cloud", wait(
            lambda: (c.cloud / "From iPhone/moved.bin").exists() and not (c.cloud / "Fotos de Reyes").exists(), 20))
        check("the Linux trash cannot be made inside iCloud", (c.cloud / f".Trash-{os.getuid()}").is_file())
        shutil.copy(o / "photo.bin", d / "halfway.bin")
        p.terminate()
        check("stopping before the upload is clean", p.wait(20) == 0 and not (c.cloud / "halfway.bin").exists())
        check("while iCloud is off the folder is not there", not d.exists())
        out, code = c.type(["sign-out"], [("Go on?", "y")])
        check("sign-out does not throw away what is still to be uploaded",
              code == 1 and "1 files are still" in out and confs[0].exists())
        d.mkdir()
        (d / "loose.txt").write_text("saved while iCloud was off")
        p = c.mount()
        check("it is uploaded when iCloud is back",
              wait(lambda: digest(c.cloud / "halfway.bin") == digest(o / "photo.bin"), 30))
        check("what was saved while off is set aside, with a notice",
              len([*c.t.glob("iCloud Drive (not uploaded*/loose.txt")]) == 1 and "notify-send" in c.calls())
        p.terminate()
        p.wait(20)

        (c.config / "expired").touch()
        out, code = c.type(["sign-in"], [("again as me@example.com", ""), ("config_2fa>", "123456"),
                                         ("Enter to close", "")])
        check("signing in again only asks for the code",
              code == 0 and "Password" not in out and not (c.config / "expired").exists())
        out, code = c.type(["uninstall"], [("Go on?", "y")])
        left = [*(c.t / "keys").iterdir(), c.config, c.t / ".cache/icloud-folders", *(c.t / f for f in installed)]
        check("uninstall leaves no session, password, copies or program", code == 0 and not [
            f for f in left if f.exists()] and sorted(x.name for x in c.cloud.iterdir()) == ["From iPhone", "halfway.bin"])
    finally:
        c.close()


def photos():
    """The photos folder is read-only."""
    c = Home("photos")
    try:
        (c.cloud / "PrimarySync").mkdir()
        (c.cloud / "PrimarySync/IMG_0001.HEIC").write_bytes(b"x" * 1000)
        c.type(["sign-in"], SIGN_IN)
        p, d = c.mount("photos"), c.t / "iCloud Photos"
        check("photos are there", wait(lambda: (d / "PrimarySync/IMG_0001.HEIC").stat().st_size == 1000, 30))
        try:
            (d / "new.jpg").write_text("x")
            check("photos cannot be written", False)
        except OSError as e:
            check("photos cannot be written", e.errno == 30, e.strerror)
        p.terminate()
        p.wait(20)
    finally:
        c.close()


def news():
    """What reaches the cloud from elsewhere appears by itself, in the time the README says."""
    c = Home("news")
    try:
        c.type(["sign-in"], SIGN_IN)
        p, d = c.mount(), c.t / "iCloud Drive"
        wait(d.is_mount, 30)
        list(d.iterdir())
        (c.cloud / "from iPhone.bin").write_bytes(b"x" * 1000)
        start = time.monotonic()
        check("something new in the cloud appears within a minute",
              wait(lambda: (d / "from iPhone.bin").exists(), 75, 1), f"{time.monotonic() - start:.0f} s")
        p.terminate()
        p.wait(20)
    finally:
        c.close()


def no_network():
    """The real rclone in every step, with the way out to the internet cut: nothing reaches Apple."""
    c = Home("nonet")
    try:
        c.script("rclone", f'exec "{RCLONE}" "$@"')
        c.env |= {"HTTPS_PROXY": "http://127.0.0.1:9", "https_proxy": "http://127.0.0.1:9"}
        out, code = c.type(["sign-in"], [*SIGN_IN[:2], SIGN_IN[3]])
        good = code == 1 and "apple.com" in out and "connection refused" in out and PASSWORD not in out
        check("the real rclone understands the settings and gets to Apple's door", good, "" if good else out[-500:])
        check("when sign-in fails nothing is kept",
              "Could not sign in" in out and not (c.config / "drive.conf").exists())
    finally:
        c.close()


def expiry():
    """A wrong code, a stale session, an account that wants a new sign-in, an old rclone and Spanish."""
    c = Home("expiry")
    try:
        out, code = c.type(["sign-in"], [*SIGN_IN[:2], ("config_2fa>", "000000"), SIGN_IN[3]])
        check("a wrong code leaves nothing", code == 1 and not (c.config / "drive.conf").exists())
        check("before signing in there are no retries", c.mount().wait(15) == 78)
        c.type(["sign-in"], SIGN_IN)
        for text, code, notices in (("HTTP error 421 returned body: Invalid global session", 1, 0),
                                    ("Failed to create file system: trust token expired, please reauth", 78, 1)):
            c.script("rclone", f'echo "{text}" >&2; exec sleep 20')
            for _ in range(2 if code == 78 else 1):
                got = c.mount().wait(20)
            check(f"“{text[-22:]}” ends with {code}", got == code
                  and len(re.findall("^notify-send", c.calls(), re.M)) == notices, f"ended with {got}")
        subprocess.run([HERE / "icloud-folders"], env=c.env, stdin=subprocess.DEVNULL)
        check("once expired, the icon opens a terminal to sign in",
              re.search(r"xdg-terminal-exec .*/icloud-folders sign-in", c.calls()) is not None)
        c.script("rclone", "echo rclone v1.73.9")
        out, code = c.type(["install"], [])
        check("an old rclone is refused", code == 1 and "1.74" in out)
        c.env["LANG"] = "es_ES.UTF-8"
        check("it speaks Spanish", "Hace falta rclone" in c.type(["install"], [])[0])
    finally:
        c.close()


def translations():
    """Every translation is of a text in use and keeps its gaps."""
    source = (HERE / "icloud-folders").read_text()
    space = {"__name__": "x", "__file__": str(HERE / "icloud-folders")}
    exec(compile(source, "icloud-folders", "exec"), space)
    import ast
    used = {node.args[0].value for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Call)
            and getattr(node.func, "id", "") == "t" and isinstance(node.args[0], ast.Constant)} | {"on", "off"}
    es = space["ES"]
    check("every text has its translation", used == set(es), str(used ^ set(es))[:200] if used != set(es) else "")
    gaps = lambda s: set(re.findall(r"\{\d\}", s))
    check("translations keep the gaps", all(gaps(a) == gaps(b) for a, b in es.items()))


def run(f):
    try:
        f()
    except Exception as e:  # a test that breaks is a failure too
        check(f"{f.__name__} broke", False, repr(e))


if __name__ == "__main__":
    threads = [threading.Thread(target=run, args=(f,)) for f in (whole, photos, news, no_network, expiry, translations)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    print(f"failures: {len(failures)}")
    sys.exit(bool(failures))
