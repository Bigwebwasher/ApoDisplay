import base64
import sqlite3
import time
from flask import abort, g, jsonify, redirect, request

from config import MAX_SECONDS
from angebote import available, database, expires, source

SLOT = "offers"


def initialize(conn):
    with conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS offer_slot(
            id TEXT PRIMARY KEY, title TEXT, pos INTEGER, seconds INTEGER,
            active INTEGER, kind TEXT, pages INTEGER)""")
        conn.execute("""INSERT OR IGNORE INTO offer_slot
            SELECT 'offers','Monatsangebote',coalesce(max(pos),0)+1,10,0,'offers',1 FROM media""")
        conn.execute("""CREATE TRIGGER IF NOT EXISTS revision_slot AFTER UPDATE ON offer_slot
            BEGIN UPDATE revision SET value=hex(randomblob(16)); END""")


def ordered(conn):
    return [dict(row) for row in conn.execute("""
        SELECT id,title,pos,seconds,active,kind,pages FROM media WHERE pos IS NOT NULL
        UNION ALL SELECT * FROM offer_slot ORDER BY pos,id""")]


def catalog(root, prefix=None):
    # A consistent snapshot for the version and the playlist, without blocking a sync.
    if "catalog" not in g:
        try:
            with database(root) as c:
                state = source(c)
                if available(state, time.time()):
                    rev = str(state["rev"])
                    if prefix and request.headers.get("X-Display-Version") == prefix + "." + rev:
                        return rev, (), None
                    skus = [r[0] for r in c.execute("SELECT sku FROM slides ORDER BY sku")]
                    g.catalog = (rev, skus, expires(state["success"]))
                else:
                    g.catalog = ("paused", [], None)
        except sqlite3.Error:
            g.catalog = ("offline", [], None)
    return g.catalog


def register(app, db, media, revision, root):
    @app.post("/change/<uid>")
    def change(uid):
        action = request.form["action"]
        with db():
            db().execute("BEGIN IMMEDIATE")
            version = request.form.get("revision")
            rows = media()
            if version is not None and version != revision(rows):
                abort(409)
            ids = [r["id"] for r in rows]
            if uid not in ids:
                abort(404)
            index = ids.index(uid)
            table = "offer_slot" if uid == SLOT else "media"
            if action == "toggle":
                db().execute(f"UPDATE {table} SET active=1-active WHERE id=?", (uid,))
            elif action == "duration":
                seconds = request.form.get("seconds", type=int)
                if rows[index]["kind"] == "video" or not seconds or not 1 <= seconds <= MAX_SECONDS:
                    abort(400)
                db().execute(f"UPDATE {table} SET seconds=? WHERE id=?", (seconds, uid))
            elif action in ("move", "up", "down"):
                if action == "move":
                    pos = request.form.get("position", type=int)
                    if version is None or pos is None or not 0 <= pos < len(ids):
                        abort(400)
                else:
                    pos = max(0, min(len(ids) - 1, index + (1 if action == "down" else -1)))
                ids.insert(pos, ids.pop(index))
                for i, key in enumerate(ids, 1):
                    target = "offer_slot" if key == SLOT else "media"
                    db().execute(f"UPDATE {target} SET pos=? WHERE id=? AND pos<>?", (i, key, i))
            elif action == "remove" and uid != SLOT:
                db().execute("UPDATE media SET pos=NULL,active=0 WHERE id=?", (uid,))
            else:
                abort(400)
            if version is not None:
                updated = revision(media())
        if version is not None:
            return jsonify(revision=updated)
        return redirect("/")

    def items():
        result = []
        for row in media():
            if not row["active"]:
                continue
            if row["id"] == SLOT:
                rev, skus, expiry = catalog(root)
                if skus:
                    result.append(
                        dict(id=SLOT, seconds=row["seconds"], offers=skus, rev=rev, expires=expiry)
                    )
                continue
            for page in range(1, row["pages"] + 1):
                key = row["id"] + (f"-{page}" if page > 1 else "")
                item = dict(id=key, seconds=row["seconds"])
                if row["kind"] == "video":
                    item["video"] = True
                result.append(item)
        return result

    @app.get("/playlist")
    def playlist():
        return jsonify(items())

    @app.get("/display/offer/<sku>")
    def display_offer(sku):
        if not db().execute("SELECT active FROM offer_slot").fetchone()[0]:
            abort(404)
        with database(root) as c:
            if not available(source(c), time.time()):
                abort(404)
            row = c.execute(
                """SELECT html,picture FROM slides JOIN offers USING(sku)
                               WHERE sku=?""",
                (sku,),
            ).fetchone()
        if not row:
            abort(404)
        src = "data:image/png;base64," + base64.b64encode(row[1]).decode("ascii")
        return (
            row[0]
            .replace('src="/angebote/bild/' + sku + '"', 'src="' + src + '"')
            .replace("</style>", "html *{cursor:none!important}</style>")
        )

    return items
