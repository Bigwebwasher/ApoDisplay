import hashlib
import os
import auth
import angebote
import operations
import playlist
import storage
import config
import subprocess
from threading import Lock
import secrets
import sqlite3
from pathlib import Path

from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
)
from PIL import Image


from media import convert


def create_app(directory=None):
    app = Flask(__name__)
    root = Path(directory or os.getenv("APO_DATA") or app.instance_path)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    key = root / "secret"
    if not key.exists():
        key.write_bytes(secrets.token_bytes(32))
    app.config.update(
        SECRET_KEY=key.read_bytes(),
        MAX_CONTENT_LENGTH=config.MAX_UPLOAD + 1024**2,
        SESSION_COOKIE_NAME="apodisplay",
        SESSION_COOKIE_SAMESITE="Strict",
    )
    password = root / "password"

    for file in (password, key):
        if file.exists():
            file.chmod(0o600)

    app.jinja_env.globals["options"] = config
    auth.register(app, password)
    angebote.register(app, root)

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(root / "display.db")
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close(error):
        if "db" in g:
            g.db.close()

    with app.app_context():
        db().execute("""CREATE TABLE IF NOT EXISTS media(
            id TEXT PRIMARY KEY, title TEXT, pos INTEGER, seconds INTEGER,
            active INTEGER)""")

        columns = {row["name"] for row in db().execute("PRAGMA table_info(media)")}
        if "kind" not in columns:
            db().execute("ALTER TABLE media ADD COLUMN kind TEXT NOT NULL DEFAULT 'image'")
        if "pages" not in columns:
            db().execute("ALTER TABLE media ADD COLUMN pages INTEGER NOT NULL DEFAULT 1")

        storage.initialize(db())
        playlist.initialize(db())
        angebote.initialize(root)

    importing = Lock()

    @app.errorhandler(sqlite3.OperationalError)
    def unavailable(error):
        app.logger.warning("Datenbankfehler: %s", error)
        return (
            "Datenbank momentan nicht verfügbar. Bitte erneut versuchen.",
            503,
            {"Retry-After": "2"},
        )

    @app.get("/activity")
    def activity():
        return "", 204

    @app.after_request
    def headers(response):
        media_response = request.endpoint in {
            "image",
            "video",
            "thumbnail",
            "logo",
        } and response.status_code in (200, 206, 304)
        response.headers["Cache-Control"] = "private, no-cache" if media_response else "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        return response

    @app.errorhandler(413)
    def too_large(error):
        flash(f"Die Datei ist zu groß. Maximal {config.UPLOAD_MIB} MiB pro Datei.")
        return redirect("/bildschirm" if request.endpoint == "screen" else "/mediathek")

    def media():
        return playlist.ordered(db())

    def revision(items):
        return hashlib.sha256(repr(items).encode()).hexdigest()

    @app.get("/")
    def home():
        items = media()
        return render_template("admin.html", items=items, revision=revision(items), offers=playlist.catalog(root)[1])

    @app.get("/mediathek")
    def library():
        items = db().execute("SELECT * FROM media ORDER BY rowid DESC").fetchall()
        return render_template("admin.html", library=True, items=items)

    @app.post("/upload")
    def upload():
        file = request.files["image"]
        uid = secrets.token_hex(16)
        if not importing.acquire(blocking=False):
            flash("Eine Datei wird gerade verarbeitet. Bitte gleich erneut versuchen.")
            return redirect("/mediathek")
        try:
            with storage.workdir(root) as tmp:
                folder = Path(tmp)
                kind, pages, seconds = convert(file, folder, uid)
                storage.thumbnail(folder, uid)
                storage.require_space(root)
                with storage.file_transaction(root, db()) as (_, install):
                    for part in folder.glob(uid + "*"):
                        install(part)
                    db().execute(
                        "INSERT INTO media (id,title,pos,seconds,active,kind,pages) VALUES (?,?,NULL,?,0,?,?)",
                        (uid, Path(file.filename).stem[:100], seconds, kind, pages),
                    )
            flash(
                "In der Mediathek gespeichert. Zur Anzeige zuerst zur Wiedergabeliste hinzufügen."
            )
        except (
            ValueError,
            OSError,
            subprocess.SubprocessError,
            Image.DecompressionBombError,
            sqlite3.Error,
        ) as exc:
            app.logger.warning("Import fehlgeschlagen (%s): %s", type(exc).__name__, str(exc)[:300])
            if isinstance(exc, subprocess.TimeoutExpired):
                flash("Die Verarbeitung hat zu lange gedauert. Bitte eine kleinere Datei wählen.")
            elif isinstance(exc, ValueError) and str(exc).startswith(("Bitte ", "Zu wenig ")):
                flash(str(exc))
            else:
                flash(
                    "Import fehlgeschlagen. Bitte Datei und Format prüfen. Geschützte PDFs werden nicht unterstützt."
                )
        finally:
            importing.release()
        return redirect("/mediathek")

    @app.post("/mediathek/<uid>")
    def manage(uid):
        action = request.form["action"]
        try:
            with storage.file_transaction(root, db()) as (remove, _):
                row = db().execute("SELECT * FROM media WHERE id=?", (uid,)).fetchone()
                if not row:
                    abort(404)
                if action == "delete":
                    if row["pos"] is not None and request.form.get("listed") != "yes":
                        flash("Das Medium ist in der Liste. Bitte die Löschung erneut bestätigen.")
                        return redirect("/mediathek")
                    for name in storage.filenames([row], {}, thumbs=True):
                        remove(name)
                    db().execute("DELETE FROM media WHERE id=?", (uid,))
                elif action == "add":
                    if row["pos"] is not None:
                        flash("Dieses Medium ist bereits in der Wiedergabeliste.")
                        return redirect("/mediathek")
                    db().execute(
                        "UPDATE media SET pos=(SELECT max(pos)+1 FROM (SELECT pos FROM media UNION ALL SELECT pos FROM offer_slot)) WHERE id=?",
                        (uid,),
                    )
                else:
                    abort(400)
            flash(
                "Medium gelöscht."
                if action == "delete"
                else "Zur Wiedergabeliste hinzugefügt. Zum Einblenden den Schalter auf „An“ stellen."
            )
        except OSError:
            app.logger.exception("Dateivorgang fehlgeschlagen")
            flash(
                "Der Dateivorgang konnte nicht vollständig abgeschlossen werden. Bitte das Protokoll prüfen."
            )
        return redirect("/mediathek")

    @app.get("/thumb/<uid>")
    def thumbnail(uid):
        accessible(uid)
        return send_from_directory(root, uid + "-thumb.jpg")

    def accessible(uid):
        item = (
            db()
            .execute(
                "SELECT * FROM media WHERE id=? AND (active OR ?)",
                (uid, bool(session.get("admin"))),
            )
            .fetchone()
        )
        if not item:
            abort(404)
        return item

    @app.get("/image/<uid>")
    def image(uid):
        key, _, page = uid.partition("-")
        item = accessible(key)
        if uid != key and (
            not page.isdecimal() or len(page) > 2 or not 2 <= int(page) <= item["pages"]
        ):
            abort(404)
        return send_from_directory(root, uid + ".jpg")

    @app.get("/video/<uid>")
    def video(uid):
        if accessible(uid)["kind"] != "video":
            abort(404)
        return send_from_directory(root, uid + ".mp4")

    @app.get("/display")
    def display():
        return render_template("display.html")

    items = playlist.register(app, db, media, revision, root)
    operations.register(app, root, db, password, items)
    with app.app_context():
        storage.reconcile(root, db(), app.logger)
    return app
