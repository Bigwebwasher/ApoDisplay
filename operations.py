import json
import logging
import os
import secrets
import shutil
import socket
import subprocess
import sqlite3
from threading import RLock
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile

import psutil
from flask import (
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
)
from PIL import Image, ImageOps
from werkzeug.security import generate_password_hash, check_password_hash

from backup import Backups
from config import VERSION, RESERVE
from playlist import catalog
import storage


UPDATE_SOCKET = Path("/run/apodisplay-update.sock")
UPDATE_STATE = Path("/var/lib/apodisplay-updates/status.json")


def software_status():
    state = {}
    try:
        state = json.loads(UPDATE_STATE.read_text())
    except (OSError, ValueError):
        pass
    if not isinstance(state, dict):
        state = {}
    if state.get("phase") not in (None, "current", "available", "done", "error"):
        pid = state.get("worker")
        if type(pid) is not int or not 0 < pid < 2**31 or not psutil.pid_exists(pid):
            state = {"phase": "error", "error": "Auftrag unterbrochen. Bitte erneut prüfen."}
    elif state.get("target") and state.get("phase") in ("available", "error"):
        try:
            target = tuple(map(int, state["target"].split(".")))
        except (AttributeError, ValueError):
            target = ()
        if len(target) != 3 or target <= tuple(map(int, VERSION.split("."))):
            state = {}
    return dict(state, installed=VERSION, enabled=UPDATE_SOCKET.is_socket())


def request_update(command):
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(5)
        client.connect(str(UPDATE_SOCKET))
        client.sendall(command.encode() + b"\n")
        with client.makefile("rb") as response:
            return response.readline(16) == b"OK\n"


CONTROL = Path("/run/apodisplay-control.sock")
ACTIONS = {
    "start": "Anzeige gestartet.",
    "stop": "Anzeige gestoppt. Das Terminal ist jetzt sichtbar.",
    "restart": "Anzeige neu gestartet.",
    "autostart on": "Autostart eingeschaltet.",
    "autostart off": "Autostart ausgeschaltet.",
}


def kiosk_status():
    if not CONTROL.is_socket():
        return None
    try:
        result = subprocess.run(
            ["/usr/bin/systemctl", "show", "apodisplay-kiosk.service",
             "-p", "ActiveState", "-p", "UnitFileState"],
            capture_output=True, text=True, timeout=2, check=True,
        )
        state = dict(line.split("=", 1) for line in result.stdout.splitlines())
        return {"active": state["ActiveState"], "enabled": state["UnitFileState"] == "enabled"}
    except (OSError, subprocess.SubprocessError, KeyError, ValueError):
        return None


def kiosk_command(action):
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(26)
        client.connect(str(CONTROL))
        client.sendall((action + "\n").encode())
        with client.makefile("rb") as response:
            if response.readline(16) != b"OK\n":
                raise OSError("Kioskaktion fehlgeschlagen")


def metrics(root):
    disk = shutil.disk_usage(root)
    ram = psutil.virtual_memory()
    minutes = int((time.time() - psutil.boot_time()) / 60)
    sensors = psutil.sensors_temperatures()
    temps = [
        s.current
        for key, group in sensors.items()
        for s in group
        if any(x in (key + s.label).lower() for x in ("cpu", "coretemp", "k10temp", "package"))
    ]
    ips = [
        a.address
        for group in psutil.net_if_addrs().values()
        for a in group
        if a.family == socket.AF_INET and not a.address.startswith("127.")
    ]
    return {
        "Prozessor": f"{psutil.cpu_percent(interval=.1):.0f} %",
        "Arbeitsspeicher": f"{ram.percent:.0f} % von {ram.total / 2**30:.1f} GiB",
        "Speicher frei": ("Wenig Speicher! " if disk.free < 4 * RESERVE else "")
        + f"{disk.free / 2**30:.1f} von {disk.total / 2**30:.1f} GiB",
        "CPU-Temperatur": f"{max(temps):.0f} °C" if temps else "Kein Sensor verfügbar",
        "Betriebszeit": f"{minutes//1440} T {(minutes//60)%24} Std. {minutes%60} Min.",
        "Netzwerk": ", ".join(ips) or "Offline",
        "ApoDisplay": VERSION,
    }


def register(app, root, db, password, playlist):
    backups = Backups(root, int(os.getenv("APO_KEEP_BACKUPS", "0")))
    logfile = root / "errors.log"
    rotated = [root / "errors.log.1", root / "errors.log.2"]
    offer_error = root / "offers-error.log"
    log_lock = RLock()
    if root == Path(os.getenv("APO_DATA") or app.instance_path):
        handler = RotatingFileHandler(logfile, maxBytes=256000, backupCount=len(rotated))
        log_lock = handler.lock
        handler.setLevel(logging.WARNING)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        app.logger.addHandler(handler)

    def settings():
        return storage.settings(db())

    viewers = {}
    viewer_lock = RLock()

    @app.get("/state")
    def state():
        current = request.args.get("current", "")[:40]
        if request.headers.get("X-ApoDisplay") == "player":
            ip = request.remote_addr
            mode = request.args.get("mode", "")[:10]
            progress = request.args.get("progress", "")[:20]
            now = time.monotonic()
            with viewer_lock:
                last = viewers.get(ip)
                if mode == "error" and (not last or last[2] != "error"):
                    app.logger.warning("Wiedergabefehler auf %s", ip)
                since = last[4] if last and last[1:4] == (current, mode, progress) else now
                viewers[ip] = (now, current, mode, progress, since)
        with db():
            db().execute("BEGIN")
            rev = storage.version(db()) + "." + VERSION
            if db().execute("SELECT active FROM offer_slot").fetchone()[0]:
                rev += "." + catalog(root, rev)[0]
            if request.headers.get("X-Display-Version") == rev:
                return "", 204
            config = settings()
            config["reload"] += "." + VERSION
            if not config["visible"]:
                config["logo"] = ""
            return jsonify(items=playlist(), version=rev, **config)

    @app.get("/logo/<uid>")
    def logo(uid):
        config = settings()
        if uid != config["logo"] or not (config["visible"] or session.get("admin")):
            abort(404)
        return send_from_directory(root, uid + ".png")

    app.jinja_env.globals["software_status"] = software_status

    @app.post("/software")
    def software():
        action = request.form["action"]
        if action == "install":
            info = software_status()
            if (info.get("phase") != "available" or not info.get("digest")
                    or request.form.get("target") != info.get("target")
                    or request.form.get("digest") != info["digest"]):
                abort(409)
            action = f'install {info["target"]} {info["digest"]}'
        elif action != "check":
            abort(400)
        try:
            if not request_update(action):
                return jsonify(error="Ein Update läuft oder das Angebot hat sich geändert."), 409
        except OSError:
            return jsonify(error="Updatedienst nicht erreichbar."), 503
        return jsonify(software_status()), 202

    @app.get("/status")
    def status():
        rows = []
        with viewer_lock:
            for ip in list(viewers):
                if time.monotonic() - viewers[ip][0] > 8:
                    del viewers[ip]
            connected = viewers.copy()
        for ip, (_, current, mode, progress, since) in connected.items():
            if current and progress and mode == "play" and time.monotonic() - since > 12:
                mode = "error"
            uid, _, page = current.partition("-")
            item = (
                db()
                .execute("SELECT title,pages FROM media WHERE id=? AND active", (uid,))
                .fetchone()
            )
            text = "Monatsangebote" if uid == "offers" else item["title"] if item else "Kein Medium"
            if item and item["pages"] > 1:
                text += " · Seite " + (page or "1")
            label = {
                "pause": "Pause",
                "black": "Schwarzbild",
                "error": "Wiedergabefehler",
                "play": "Wiedergabe",
            }.get(mode, "Verbunden")
            rows.append(f"{ip} · {label}" + ("" if mode == "black" else " · " + text))
        return jsonify(
            viewers=rows, metrics=metrics(root) if request.args.get("metrics") else {},
            software=software_status() if request.args.get("metrics") else None,
            kiosk=kiosk_status() if request.args.get("kiosk") else None,
        )

    @app.post("/kiosk")
    def kiosk():
        action = request.form["action"]
        if action not in ACTIONS:
            abort(400)
        try:
            kiosk_command(action)
            flash(ACTIONS[action])
        except OSError:
            app.logger.exception("Kioskaktion fehlgeschlagen")
            flash("Kiosk nicht erreichbar oder Aktion fehlgeschlagen. Bitte Status prüfen.")
        return redirect("/bildschirm")

    @app.route("/bildschirm", methods=["GET", "POST"])
    def screen():
        if request.method == "GET":
            return render_template("admin.html", screen=True, config=settings(), kiosk=kiosk_status())
        action = request.form["action"]
        with storage.file_transaction(root, db()) as (remove, install):
            cfg = settings()
            if action in ("pause", "resume"):
                cfg["paused"] = action == "pause"
            elif action in ("black", "show"):
                cfg["black"] = action == "black"
            elif action == "reload":
                cfg["reload"] = secrets.token_hex(8)
            elif action == "design":
                if (
                    request.form["effect"] not in ("none", "fade", "slide")
                    or request.form["corner"] not in ("tl", "tr", "bl", "br")
                    or request.form["size"] not in ("10", "14", "20")
                ):
                    abort(400)
                upload = request.files.get("logo")
                if upload:
                    try:
                        with Image.open(upload, formats=["PNG", "JPEG", "WEBP"]) as img:
                            if img.width * img.height > 12000000:
                                raise ValueError()
                            img.thumbnail((1200, 600))
                            uid = secrets.token_hex(16)
                            storage.require_space(root, 4 * 1024**2)
                            with storage.workdir(root) as tmp:
                                path = Path(tmp) / (uid + ".png")
                                ImageOps.exif_transpose(img).convert("RGBA").save(path)
                                install(path)
                    except (ValueError, Image.DecompressionBombError, OSError):
                        flash("Bitte ein gültiges Logo bis 12 Megapixel auswählen.")
                        return redirect("/bildschirm")
                    if cfg["logo"]:
                        remove(cfg["logo"] + ".png")
                    cfg["logo"] = uid
                cfg.update(
                    effect=request.form["effect"],
                    corner=request.form["corner"],
                    size=request.form["size"],
                    visible=bool(cfg["logo"] and "visible" in request.form),
                )
                flash("Gestaltung gespeichert.")
            else:
                abort(400)
            storage.store(db(), cfg)
        return redirect("/bildschirm")

    @app.post("/passwort")
    def change_password():
        new = request.form["new"]
        with db():
            db().execute("BEGIN IMMEDIATE")
            if not check_password_hash(password.read_text(), request.form["current"]):
                flash("Das bisherige Passwort stimmt nicht.")
            elif not 10 <= len(new) <= 256 or new != request.form["repeat"]:
                flash("Beide Eingaben müssen übereinstimmen und mindestens 10 Zeichen lang sein.")
            else:
                with NamedTemporaryFile(dir=root, delete=False, mode="w") as f:
                    f.write(generate_password_hash(new, method="scrypt"))
                os.replace(f.name, password)
                session.clear()
                flash("Passwort geändert. Bitte erneut anmelden.")
                return redirect("/login")
        return redirect("/system")

    @app.get("/sicherung/<name>")
    def download(name):
        if name not in backups.names():
            abort(404)
        return send_from_directory(backups.folder, name, as_attachment=True)

    @app.route("/system", methods=["GET", "POST"])
    def system():
        if request.method == "GET":
            with log_lock:
                errors = (
                    logfile.read_text(errors="replace").splitlines()[-12:]
                    if logfile.exists()
                    else []
                )
                if offer_error.is_file():
                    errors.insert(0, offer_error.read_text(errors="replace"))
                has_logs = bool(errors) or any(path.exists() for path in rotated)
            return render_template(
                "admin.html",
                system=True,
                archives=backups.names(),
                errors=errors,
                has_logs=has_logs,
            )
        action = request.form["action"]
        if action == "clear_logs":
            try:
                # Keep the open logging handler attached to the same file.
                with log_lock:
                    for path in rotated:
                        path.unlink(missing_ok=True)
                    logfile.write_bytes(b"")
                    offer_error.unlink(missing_ok=True)
                flash("Fehlerprotokolle gelöscht.")
            except OSError:
                flash("Die Fehlerprotokolle konnten nicht vollständig gelöscht werden.")
            return redirect("/system")
        if not backups.lock.acquire(blocking=False):
            flash("Eine Sicherung oder Wiederherstellung läuft bereits.")
            return redirect("/system")
        try:
            if action == "backup":
                backups.snapshot(db())
                backups.prune()
                flash("Sicherung angelegt.")
            elif action in ("restore", "delete"):
                name = request.form["name"]
                if name not in backups.names():
                    abort(404)
                if action == "restore":
                    missing = backups.restore(db(), name)
                    if missing:
                        flash(
                            "Wiederhergestellt. Die vorherige Sicherung enthält nur vollständig vorhandene Medien."
                        )
                    else:
                        flash("Wiederhergestellt. Der vorherige Stand ist ebenfalls gesichert.")
                else:
                    (backups.folder / name).unlink()
                    flash("Sicherung gelöscht.")
            else:
                abort(400)
        except (
            OSError,
            sqlite3.Error,
            BadZipFile,
            ValueError,
            KeyError,
            TypeError,
            OverflowError,
            Image.DecompressionBombError,
        ) as exc:
            app.logger.exception("Sicherung oder Wiederherstellung fehlgeschlagen")
            if isinstance(exc, ValueError) and str(exc).startswith(
                ("Zu wenig", "Zwischenzeitliche")
            ):
                flash(str(exc))
            else:
                flash("Vorgang fehlgeschlagen. Speicherplatz und Fehlerprotokoll prüfen.")
        finally:
            backups.lock.release()
        return redirect("/system")
