"""Explicit release checks only. Also used by the local installer."""
import fcntl
import socket
import time
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.error import URLError
from urllib.request import Request, urlopen

REPO = "Bigwebwasher/ApoDisplay"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
INSTALLED = Path("/opt/apodisplay/app/config.py")
LIMIT = 16 * 1024 * 1024


def version(text):
    if not re.fullmatch(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", text):
        raise ValueError("Ungültige Versionsnummer")
    return tuple(map(int, text.split(".")))


def local_version(path):
    match = re.search(r'^VERSION = "([0-9.]+)"$', path.read_text(), re.M)
    if not match:
        raise ValueError("Installierte Version nicht lesbar")
    version(match[1])
    return match[1]


def download(url):
    request = Request(url, headers={"User-Agent": "ApoDisplay-Updater"})
    with urlopen(request, timeout=30) as response:
        if not response.url.startswith("https://"):
            raise ValueError("Unsicheres Downloadziel")
        data = response.read(LIMIT + 1)
    if not 0 < len(data) <= LIMIT:
        raise ValueError("Unzulässige Downloadgröße")
    return data


def latest(current):
    release = json.loads(download(API))
    tag = release["tag_name"]
    if release["draft"] or release["prerelease"] or not tag.startswith("v"):
        raise ValueError("Keine stabile Version")
    if version(tag[1:]) <= version(current):
        return None
    url = f"https://github.com/{REPO}/releases/download/{tag}/install.sh"
    assets = [a for a in release["assets"] if a["name"] == "install.sh"]
    if len(assets) != 1 or assets[0]["browser_download_url"] != url:
        raise ValueError("Installationspaket fehlt oder Downloadziel stimmt nicht")
    digest = assets[0].get("digest") or ""
    if not re.fullmatch("sha256:[0-9a-f]{64}", digest):
        raise ValueError("SHA-256-Prüfsumme fehlt")
    return dict(target=tag[1:], url=url, digest=digest, notes=(release.get("body") or "")[:6000])


def apply_release(release, report=None):
    if os.geteuid():
        raise PermissionError("Bitte sudo apodisplay update verwenden")
    if report:
        report("download")
    payload = download(release["url"])
    if "sha256:" + hashlib.sha256(payload).hexdigest() != release["digest"]:
        raise ValueError("Prüfsumme stimmt nicht. Update abgebrochen.")
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "install.sh"
        script.write_bytes(payload)
        command = ["/bin/bash", str(script), "--expected", release["target"]]
        if not report:
            subprocess.run(command, check=True)
            return
        report("checked")
        with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              text=True, errors="replace",
                              env=dict(os.environ, APODISPLAY_WEB_PROGRESS="1")) as process:
            for line in process.stdout:
                if line.startswith("APODISPLAY_STEP="):
                    report(line.strip().partition("=")[2])
                else:
                    print(line.rstrip(), flush=True)
            if process.wait():
                raise RuntimeError("Installation fehlgeschlagen")


def update(check):
    current = local_version(INSTALLED)
    print("Installiert:", current, flush=True)
    release = latest(current)
    if not release:
        print("Kein neueres Release verfügbar.")
        return
    print("Verfügbar: v" + release["target"], flush=True)
    if not check:
        apply_release(release)


STATE = Path("/var/lib/apodisplay-updates/status.json")
LOCK = Path("/run/apodisplay-update.lock")


def save(state):
    with tempfile.NamedTemporaryFile(dir=STATE.parent, mode="w", delete=False) as out:
        json.dump(state, out)
        os.fchmod(out.fileno(), 0o644)
    os.replace(out.name, STATE)


def serve(conn):
    # The socket accepts no URL, filename or shell arguments.
    conn.settimeout(4)
    with conn.makefile("rb") as stream:
        request = stream.readline(120)
    with LOCK.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            conn.sendall(b"BUSY\n")
            return
        current = local_version(INSTALLED)
        checking = request == b"check\n"
        # A fresh check must also recover an interrupted status write.
        state = {} if checking or not STATE.exists() else json.loads(STATE.read_text())
        if not checking and not (
            state.get("phase") == "available" and
            request == f'install {state["target"]} {state["digest"]}\n'.encode()
        ):
            conn.sendall(b"INVALID\n")
            return

        def report(phase, **extra):
            state.update(phase=phase, worker=os.getpid(), **extra)
            save(state)

        report("checking" if checking else "confirming", error="")
        try:
            conn.sendall(b"OK\n")
        except OSError:
            report("error", error="Auftrag unterbrochen. Bitte neu prüfen.")
            return
        try:
            release = latest(current)
            state["checked"] = int(time.time())
            if not release:
                state.clear()
                report("current", checked=int(time.time()))
            elif checking:
                report("available", **release)
            elif (state["target"], state["digest"]) != (release["target"], release["digest"]):
                report("available", error="Das Angebot hat sich geändert. Bitte erneut bestätigen.", **release)
            else:
                apply_release(release, report)
                if local_version(INSTALLED) != release["target"]:
                    raise RuntimeError("Zielversion nicht gefunden")
                report("done", notes="")
        except Exception as exc:
            print("Update:", exc, file=sys.stderr)
            if state["phase"] == "restored":
                error = "Installation fehlgeschlagen. Vorheriger Stand wiederhergestellt."
            elif isinstance(exc, (URLError, TimeoutError, ConnectionError)):
                error = "GitHub nicht erreichbar. Bitte Internetverbindung prüfen und erneut versuchen."
            elif isinstance(exc, ValueError):
                error = "Release oder Prüfsumme ungültig. Installation abgebrochen."
            else:
                error = "Update fehlgeschlagen. Bitte das Dienstprotokoll prüfen."
            report("error", error=error)


if __name__ == "__main__":
    try:
        if sys.argv[1] == "--socket":
            with socket.socket(fileno=0) as conn:
                serve(conn)
        elif sys.argv[1] == "version":
            print("ApoDisplay", local_version(INSTALLED))
        elif sys.argv[1] in ("check-update", "update"):
            update(sys.argv[1] == "check-update")
        else:
            sys.exit(2)
    except (OSError, URLError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        sys.exit(f"Update nicht möglich. {exc}")
