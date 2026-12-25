"""Install a local ApoDisplay release and recover the previous installation on failure."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.request import build_opener, ProxyHandler

SOURCE = Path(__file__).resolve().parent
sys.path.insert(0, str(SOURCE))
from update import local_version, version

APP = Path("/opt/apodisplay/app")
DATA = Path("/var/lib/apodisplay")
UNITS = Path("/etc/systemd/system")
BACKUPS = Path("/var/backups/apodisplay")
KIOSK = "apodisplay-kiosk"
WEB = "apodisplay"
CONTROL = "apodisplay-control.socket"
OFFERS = "apodisplay-offers.service"
TRIGGERS = ("apodisplay-offers.path", "apodisplay-offers.timer")
PACKAGES = "tzdata ca-certificates python3-flask python3-pil gunicorn poppler-utils ffmpeg python3-psutil".split()
GRAPHICS = """procps cage wlrctl python3-gi gir1.2-webkit-6.0 gstreamer1.0-libav
gstreamer1.0-plugins-good gstreamer1.0-plugins-base
fonts-dejavu-core libgl1-mesa-dri kbd dbus-user-session""".split()


def call(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def active(unit):
    return subprocess.run(["systemctl", "is-active", "--quiet", unit]).returncode == 0


def platform_check():
    import platform
    info = platform.freedesktop_os_release()
    arch = subprocess.check_output(["dpkg", "--print-architecture"], text=True).strip()
    if (info["ID"], info["VERSION_ID"]) != ("ubuntu", "26.04") or arch not in ("amd64", "arm64"):
        raise ValueError("Erforderlich ist Ubuntu Server 26.04 LTS auf amd64 oder arm64.")
    if not Path("/run/systemd/system").is_dir():
        raise ValueError("systemd ist nicht aktiv.")
    print("Ubuntu 26.04 LTS ·", arch, flush=True)


def packages(kiosk, offline):
    needed = PACKAGES + (GRAPHICS if kiosk else [])
    missing = []
    for name in needed:
        query = subprocess.run(["dpkg-query", "-W", "-f=${Status}", name],
                               capture_output=True, text=True)
        if query.stdout != "install ok installed":
            missing.append(name)
    if not missing:
        return
    if offline:
        raise ValueError("Offline fehlen Pakete: " + " ".join(missing))
    env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
    call("apt-get", "update", env=env)
    call("apt-get", "install", "-y", "--no-install-recommends", *missing, env=env)


def paths(kiosk):
    files = [APP, DATA, APP.parent / "update.py", Path("/usr/local/bin/apodisplay"),
             UNITS / "apodisplay.service", UNITS / "apodisplay-update.socket",
             UNITS / "apodisplay-update@.service"]
    files.extend(UNITS / name for name in (OFFERS, *TRIGGERS))
    if kiosk:
        files += [APP.parent / "kiosk.py", UNITS / (KIOSK + ".service"),
                  UNITS / CONTROL, UNITS / "apodisplay-control@.service"]
    return files


def snapshot(files):
    BACKUPS.mkdir(mode=0o700, parents=True, exist_ok=True)
    total = sum(int(subprocess.check_output(["du", "-sk", p]).split()[0]) * 1024
                for p in files if p.exists())
    if shutil.disk_usage(BACKUPS).free < total + 256 * 1024**2:
        raise ValueError("Zu wenig Speicherplatz für die Updatesicherung.")
    folder = Path(tempfile.mkdtemp(prefix="update-", dir=BACKUPS))
    for path in files:
        if path.exists():
            saved = folder / path.relative_to("/")
            saved.parent.mkdir(parents=True, exist_ok=True)
            call("cp", "-a", path, saved)
    print("Updatesicherung:", folder, flush=True)
    return folder


def retain_backups(current):
    # Only successful updates from this installer carry a marker. Keep the
    # current backup and its predecessor even if the system clock changed.
    try:
        previous = []
        for folder in BACKUPS.glob("update-????????"):
            marker = folder / ".apodisplay-success"
            if folder == current or folder.is_symlink() or not folder.is_dir():
                continue
            if marker.is_symlink() or not marker.is_file() or (folder / "failed").exists():
                continue
            number = marker.read_bytes().strip()
            if number.isdigit() and len(number) <= 20:
                previous.append((int(number), folder))
        previous.sort(reverse=True)
        sequence = previous[0][0] + 1 if previous else 1
        with (current / ".apodisplay-success").open("x") as marker:
            marker.write(str(sequence))
        for _, folder in previous[1:]:
            shutil.rmtree(folder)
    except OSError as exc:
        print(f"Updatesicherungen bitte manuell prüfen. {exc}", file=sys.stderr)


def restore(folder, files):
    for path in files:
        saved = folder / path.relative_to("/")
        if path.exists():
            # Keep the failed state for diagnosis, away from normal application data.
            failed = folder / "failed" / path.relative_to("/")
            failed.parent.mkdir(parents=True, exist_ok=True)
            call("mv", path, failed)
        if saved.exists():
            call("mv", saved, path)


def verify(display):
    http = build_opener(ProxyHandler({}))
    for attempt in range(2):
        if attempt:
            print("Webdienst antwortet nicht. Einmaliger Neustart …", flush=True)
            call("systemctl", "restart", WEB)
        for _ in range(12):
            time.sleep(1)
            try:
                with http.open("http://127.0.0.1:8080/state", timeout=2) as res:
                    if not isinstance(json.load(res)["items"], list):
                        raise ValueError("Ungültige Wiedergabeliste")
                if active(WEB):
                    break
            except (OSError, ValueError, KeyError, TypeError):
                continue
        else:
            continue
        break
    else:
        raise RuntimeError("Webdienst antwortet auch nach Neustart nicht auf Port 8080.")

    if not display:
        return
    stable = None
    for _ in range(25):
        time.sleep(1)
        pid = subprocess.check_output(
            ["systemctl", "show", KIOSK, "-p", "MainPID", "--value"], text=True
        ).strip()
        if not active(KIOSK) or pid == "0" or pid != stable:
            stable = pid
            continue
        if not subprocess.run(["pgrep", "-g", pid, "-f", "WebKitWebProcess"],
                              stdout=subprocess.DEVNULL).returncode:
            return
    raise RuntimeError("Lokale Anzeige startet nicht.")


def progress(stage):
    if os.getenv("APODISPLAY_WEB_PROGRESS") == "1":
        print("APODISPLAY_STEP=" + stage, flush=True)


def install(args):
    platform_check()
    new = local_version(SOURCE.parent / "config.py")
    if args.expected and args.expected != new:
        raise ValueError("Paketversion stimmt nicht mit dem Release überein.")
    existing = APP.is_dir()
    has_kiosk = (UNITS / (KIOSK + ".service")).exists()
    kiosk = has_kiosk if existing else not args.web_only
    if existing:
        old = local_version(APP / "config.py")
        if version(new) < version(old):
            raise ValueError("Ein Downgrade wird nicht automatisch durchgeführt.")
        if not (DATA / "password").is_file() or not (DATA / "display.db").is_file():
            raise ValueError("Unvollständige Installation. Datenverzeichnis prüfen.")
        print(f"ApoDisplay {old} → {new}", flush=True)
    elif DATA.exists() and any(DATA.iterdir()):
        raise ValueError("Vorhandene Daten ohne zugehörige Installation. Bitte zuerst prüfen.")
    if kiosk and not any(Path("/dev/dri").glob("card*")):
        raise ValueError("Keine Grafikkarte gefunden. Für reinen Webbetrieb --web-only wählen.")
    files = paths(kiosk)
    if existing and args.web_only and has_kiosk:
        raise ValueError("Eine Kioskinstallation kann nicht per --web-only umgestellt werden.")
    if any(p.is_symlink() for p in files):
        raise ValueError("Unerwarteter symbolischer Link im Installationsziel.")
    packages(kiosk, args.offline)
    # The VMware test display may not expose an EGL-capable GPU.
    graphics = Path("/etc/apodisplay-kiosk.conf")
    if kiosk and not existing and not graphics.exists() and any(
        "DRIVER=vmwgfx" in path.read_text()
        for path in Path("/sys/class/drm").glob("card*/device/uevent")
    ):
        with graphics.open("x") as config:
            config.write("WLR_RENDERER=pixman\nGSK_RENDERER=cairo\nWEBKIT_DISABLE_DMABUF_RENDERER=1\n")
        print("VMware-Grafik erkannt. Software-Rendering eingerichtet.")
    call("bash", "-n", SOURCE / "install.sh")
    running = existing and active(WEB)
    display = active(KIOSK) if has_kiosk else kiosk
    control = has_kiosk and active(CONTROL)
    first_update_socket = not (UNITS / "apodisplay-update.socket").exists()
    previous = [unit for unit in TRIGGERS if (UNITS / unit).exists() and active(unit)]
    first_triggers = [unit for unit in TRIGGERS if not (UNITS / unit).exists()]
    folder = None
    try:
        if existing:
            progress("backup")
            if control:
                call("systemctl", "stop", CONTROL)
            if display:
                call("systemctl", "stop", KIOSK)
            if running:
                call("systemctl", "stop", WEB)
            if previous:
                call("systemctl", "stop", *previous)
            if (UNITS / OFFERS).exists():
                call("systemctl", "stop", OFFERS)
            folder = snapshot(files)
        progress("install")
        call("bash", SOURCE / "install.sh", *(["--kiosk"] if kiosk else []),
             env=dict(os.environ, DEBIAN_FRONTEND="noninteractive"))
        progress("restart")
        if existing and display:
            call("systemctl", "start", KIOSK)
        if not existing and not kiosk:
            call("systemctl", "--quiet", "enable", WEB)
        progress("verify")
        verify(display)
        if not (DATA / "angebote.sqlite").is_file():
            raise RuntimeError("Angebotsdatenbank fehlt.")
        call("systemctl", "--quiet", "enable", "--now", *TRIGGERS)
        if not all(active(unit) for unit in TRIGGERS):
            raise RuntimeError("Automatischer Angebotsabruf ist nicht aktiv.")
        if existing and not running and not display:
            call("systemctl", "stop", WEB)
    except BaseException:
        if existing:
            progress("rollback")
            print("Installation fehlgeschlagen. Vorherigen Zustand wiederherstellen.", flush=True)
            if folder:
                if first_triggers:
                    subprocess.run(["systemctl", "--quiet", "disable", *first_triggers])
                subprocess.run(["systemctl", "stop", *TRIGGERS, OFFERS])
                for unit in ([CONTROL, KIOSK, WEB] if kiosk else [WEB]):
                    subprocess.run(["systemctl", "stop", unit])
                if first_update_socket:
                    subprocess.run(["systemctl", "disable", "--now", "apodisplay-update.socket"])
                restore(folder, files)
                call("systemctl", "daemon-reload")
            for unit, enabled in ((WEB, running), (CONTROL, control), (KIOSK, display)):
                if enabled:
                    call("systemctl", "start", unit)
            if previous:
                call("systemctl", "start", *previous)
            if running:
                verify(display)
            progress("restored")
            print("Vorheriger Stand wiederhergestellt.", flush=True)
        raise
    if folder:
        retain_backups(folder)
    print(f"ApoDisplay {new} erfolgreich installiert.")
    addresses = subprocess.check_output(["hostname", "-I"], text=True).split()
    for addr in addresses:
        if ":" not in addr:
            print(f"Verwaltung: http://{addr}:8080/")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--web-only", action="store_true", help="Erstinstallation ohne Kiosk")
    parser.add_argument("--expected", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if os.geteuid():
        sys.exit("Bitte mit sudo starten.")
    with open("/run/apodisplay-install.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        install(args)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(f"Installation abgebrochen. {exc}")
