"""Media files are immutable. Only names owned by ApoDisplay are managed."""

import json
import re
import shutil
from contextlib import contextmanager
from tempfile import TemporaryDirectory

from PIL import Image

from config import DEFAULTS, RESERVE

OWNED = re.compile(r"[0-9a-f]{32}(?:(?:-[0-9]{1,2}|-thumb)?\.jpg|\.mp4|\.png)")


def require_space(root, needed=0):
    if shutil.disk_usage(root).free < needed + RESERVE:
        raise ValueError("Zu wenig Speicherplatz. Bitte Platz freigeben und erneut versuchen.")


def filenames(items, config, thumbs=False):
    for item in items:
        uid = item["id"]
        yield uid + ".jpg"
        if thumbs:
            yield uid + "-thumb.jpg"
        for page in range(2, item["pages"] + 1):
            yield f"{uid}-{page}.jpg"
        if item["kind"] == "video":
            yield uid + ".mp4"
    if config.get("logo"):
        yield config["logo"] + ".png"


def thumbnail(folder, uid):
    with Image.open(folder / (uid + ".jpg")) as img:
        img.thumbnail((480, 270), Image.Resampling.LANCZOS)
        img.convert("RGB").save(folder / (uid + "-thumb.jpg"), quality=82)


def settings(conn):
    raw = conn.execute("SELECT config FROM settings WHERE id=1").fetchone()[0]
    return DEFAULTS | json.loads(raw)


def store(conn, config):
    conn.execute("UPDATE settings SET config=? WHERE id=1", (json.dumps(config),))


def version(conn):
    return conn.execute("SELECT value FROM revision").fetchone()[0]


def initialize(conn):
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY, config TEXT)")
        conn.execute("INSERT OR IGNORE INTO settings VALUES (1,?)", (json.dumps(DEFAULTS),))
        conn.execute("CREATE TABLE IF NOT EXISTS revision(id INTEGER PRIMARY KEY, value TEXT)")
        conn.execute("INSERT OR IGNORE INTO revision VALUES (1,hex(randomblob(16)))")
        for table in ("media", "settings"):
            for event in ("INSERT", "UPDATE", "DELETE"):
                conn.execute(f"""CREATE TRIGGER IF NOT EXISTS revision_{table}_{event}
                    AFTER {event} ON {table} BEGIN
                    UPDATE revision SET value=hex(randomblob(16)); END""")


def reconcile(root, conn, logger):
    """Run before serving, never during an upload. Recover interrupted deletes."""
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        items = conn.execute("SELECT * FROM media").fetchall()
        keep = set(filenames(items, settings(conn), thumbs=True))
        for path in root.glob(".removed-*"):
            name = path.name.removeprefix(".removed-")
            if OWNED.fullmatch(name):
                if name in keep and not (root / name).exists():
                    path.rename(root / name)
                else:
                    path.unlink()
        for path in root.iterdir():
            if OWNED.fullmatch(path.name) and path.name not in keep:
                path.unlink()
            if path.name.startswith(".apo-work-") and path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
        for item in items:
            uid = item["id"]
            if not (root / (uid + "-thumb.jpg")).exists():
                try:
                    thumbnail(root, uid)
                except (OSError, ValueError, Image.DecompressionBombError):
                    logger.warning("Vorschaubild fehlt für %s", uid)
        for name in filenames(items, settings(conn)):
            if not (root / name).is_file():
                logger.warning("Wiedergabedatei fehlt: %s", name)


@contextmanager
def file_transaction(root, conn):
    """Move files aside under the DB write lock. Restore them on rollback."""
    moved = []
    installed = []

    def remove(name):
        if not OWNED.fullmatch(name):
            raise ValueError("Ungültiger Dateiname")
        path = root / name
        if path.exists():
            old = root / (".removed-" + name)
            path.replace(old)
            moved.append((old, path))

    def install(path):
        remove(path.name)
        dest = root / path.name
        path.replace(dest)
        installed.append(dest)

    conn.execute("BEGIN IMMEDIATE")
    try:
        yield remove, install
        conn.commit()
    except BaseException:
        try:
            for path in installed:
                path.unlink(missing_ok=True)
            for old, path in reversed(moved):
                old.replace(path)
        finally:
            conn.rollback()
        raise
    for old, _ in moved:
        old.unlink(missing_ok=True)


def workdir(root):
    return TemporaryDirectory(dir=root, prefix=".apo-work-")
