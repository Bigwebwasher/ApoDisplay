from flask import abort, jsonify, redirect, request


def register(app, db, media, revision):
    @app.post("/change/<uid>")
    def change(uid):
        action = request.form["action"]
        with db():
            db().execute("BEGIN IMMEDIATE")
            version = request.form.get("revision")
            if version is not None and version != revision(media()):
                abort(409)
            row = (
                db()
                .execute("SELECT * FROM media WHERE pos IS NOT NULL AND id=?", (uid,))
                .fetchone()
            )
            if not row:
                abort(404)
            if action == "toggle":
                db().execute("UPDATE media SET active=1-active WHERE id=?", (uid,))
            elif action == "duration":
                seconds = request.form.get("seconds", type=int)
                if row["kind"] == "video" or not seconds or not 1 <= seconds <= 3600:
                    abort(400)
                db().execute("UPDATE media SET seconds=? WHERE id=?", (seconds, uid))
            elif action == "move":
                position = request.form.get("position", type=int)
                ids = [item["id"] for item in media()]
                if version is None or position is None or not 0 <= position < len(ids):
                    abort(400)
                ids.remove(uid)
                ids.insert(position, uid)
                db().executemany("UPDATE media SET pos=? WHERE id=?", enumerate(ids, 1))
            elif action in ("up", "down"):
                query = (
                    "pos < ? ORDER BY pos DESC" if action == "up" else "pos > ? ORDER BY pos ASC"
                )
                other = (
                    db()
                    .execute("SELECT * FROM media WHERE " + query + " LIMIT 1", (row["pos"],))
                    .fetchone()
                )
                if other:
                    db().executemany(
                        "UPDATE media SET pos=? WHERE id=?",
                        [(other["pos"], uid), (row["pos"], other["id"])],
                    )
            elif action == "remove":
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
        for row in db().execute(
            "SELECT * FROM media WHERE active AND pos IS NOT NULL ORDER BY pos"
        ):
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

    return items
