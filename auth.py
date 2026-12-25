"""One local admin account. Rate limits are per address and process."""

import hashlib
import secrets
import time
from threading import Lock

from flask import abort, flash, redirect, render_template, request, session
from werkzeug.security import generate_password_hash, check_password_hash

from config import IDLE_SECONDS, LOGIN_LIMIT, LOGIN_WINDOW

PUBLIC = {"display_offer", "state", "logo", "login", "static", "image", "video", "playlist", "display"}


def register(app, password):
    attempts = {}
    lock = Lock()

    app.jinja_env.globals["idle_seconds"] = IDLE_SECONDS

    @app.cli.command("init")
    def initialize():
        pwd = secrets.token_urlsafe(15)
        with password.open("x") as out:
            password.chmod(0o600)
            out.write(generate_password_hash(pwd, method="scrypt"))
        print(pwd)

    @app.before_request
    def protect():
        now = int(time.time())
        if session.get("admin"):
            if (
                not 0 <= now - session.get("last", 0) < IDLE_SECONDS
                or session.get("identity") != hashlib.sha256(password.read_bytes()).hexdigest()
            ):
                session.clear()
            elif request.endpoint not in PUBLIC | {"status", "thumbnail"}:
                session["last"] = now
        if request.endpoint not in PUBLIC and not session.get("admin"):
            return redirect("/login")
        if request.method == "POST":
            if not session.get("token") or request.form.get("token") != session["token"]:
                abort(403)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        session.setdefault("token", secrets.token_urlsafe())
        if request.method == "POST":
            ip = request.remote_addr
            now = time.monotonic()
            with lock:
                for key in list(attempts):
                    attempts[key] = [t for t in attempts[key] if now - t < LOGIN_WINDOW]
                    if not attempts[key]:
                        del attempts[key]
                if len(attempts.get(ip, [])) >= LOGIN_LIMIT:
                    flash("Zu viele Anmeldungen. Bitte in einer Minute erneut versuchen.")
                    return render_template("admin.html", login=True), 429
                attempts.setdefault(ip, []).append(now)
            stored = password.read_text()
            if check_password_hash(stored, request.form["password"]):
                with lock:
                    attempts.pop(ip, None)
                session.clear()
                session.update(
                    admin=True,
                    last=int(time.time()),
                    token=secrets.token_urlsafe(),
                    identity=hashlib.sha256(stored.encode()).hexdigest(),
                )
                return redirect("/")
            flash("Das Passwort stimmt nicht.")
        return render_template("admin.html", login=True)

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect("/login")
