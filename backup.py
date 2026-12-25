"""Local snapshots. Pin immutable files briefly, then stream outside SQLite."""

import json
import os
import re
import secrets
import shutil
import stat
from contextlib import contextmanager
from datetime import datetime
from io import BytesIO
from pathlib import Path
from threading import Lock
from zipfile import ZipFile, ZIP_STORED, BadZipFile

from PIL import Image

import angebote
import folien
from config import DEFAULTS, MAX_PAGES, MAX_VIDEO
from storage import (
    filenames,
    file_transaction,
    require_space,
    settings,
    store,
    thumbnail,
    version,
    workdir,
)


def validate(data):
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise BadZipFile()
    cfg = data["config"]
    if not isinstance(cfg, dict) or set(cfg) - set(DEFAULTS):
        raise BadZipFile()
    cfg = DEFAULTS | cfg
    if (
        cfg["effect"] not in ("fade", "slide", "none")
        or cfg["size"] not in ("10", "14", "20")
        or cfg["corner"] not in ("tl", "tr", "bl", "br")
        or not re.fullmatch(r"(?:[0-9a-f]{32})?", cfg["logo"])
        or any(type(cfg[key]) is not bool for key in ("paused", "black", "visible"))
        or (cfg["visible"] and not cfg["logo"])
    ):
        raise BadZipFile()
    ids, positions = set(), set()
    for row in data["items"]:
        if not isinstance(row, dict):
            raise BadZipFile()
        uid, pos, pages = row["id"], row["pos"], row["pages"]
        if (
            not re.fullmatch("[a-f0-9]{32}", uid)
            or uid in ids
            or not isinstance(row["title"], str)
            or len(row["title"]) > 100
            or row["kind"] not in ("pdf", "image", "video")
            or type(pages) is not int
            or not 1 <= pages <= MAX_PAGES
            or (row["kind"] != "pdf" and pages != 1)
            or type(row["seconds"]) is not int
            or not 1 <= row["seconds"] <= (MAX_VIDEO if row["kind"] == "video" else 3600)
            or type(row["active"]) is not int
            or row["active"] not in (0, 1)
            or (pos is None and row["active"])
            or (pos is not None and (type(pos) is not int or pos < 1 or pos in positions))
        ):
            raise BadZipFile()
        positions.add(pos)
        ids.add(uid)
    return data["items"], cfg


@contextmanager
def catalog(conn, root):
    # A single SQLite transaction protects both databases during restore.
    conn.execute("ATTACH DATABASE ? AS shop", (str(root / "angebote.sqlite"),))
    try:
        yield
    finally:
        conn.execute("DETACH DATABASE shop")


def revisions(conn):
    return version(conn), conn.execute("SELECT rev FROM shop.source").fetchone()[0]


def save_offers(conn, archive, root):
    state = conn.execute(
        "SELECT shop,seller,success,due,empty_since,error FROM shop.source"
    ).fetchone()
    slot = conn.execute("SELECT pos,seconds,active FROM offer_slot").fetchone()
    hidden = [r[0] for r in conn.execute("SELECT sku FROM shop.hidden")]
    products = []
    size = conn.execute("SELECT coalesce(sum(length(picture)),0) FROM shop.offers").fetchone()[0]
    require_space(root, size)
    for row in conn.execute("SELECT * FROM shop.offers ORDER BY rowid"):
        products.append(row[:-1])
        archive.writestr(f"offers/{row[0]}.png", row[-1])
    return dict(source=dict(state), slot=dict(slot), hidden=hidden, products=products)


def offer_files(data, items):
    state, slot = data["source"], data["slot"]
    products, hidden = data["products"], data["hidden"]
    url = state["shop"]
    if (
        not isinstance(url, str)
        or (url and angebote.shop_url(url) != url)
        or not isinstance(state["seller"], str)
        or not isinstance(state["error"], str)
        or any(
            type(state[k]) is not int or not 0 <= state[k] < 253402214400
            for k in ("success", "due", "empty_since")
        )
        or any(type(slot[k]) is not int for k in ("pos", "seconds", "active"))
        or not 1 <= slot["pos"] <= 2147483647
        or slot["pos"] in {i["pos"] for i in items}
        or not 1 <= slot["seconds"] <= 3600
        or slot["active"] not in (0, 1)
        or not isinstance(hidden, list)
        or not isinstance(products, list)
        or (not url and (products or hidden))
        or len(products) > 300
        or any(not re.fullmatch(r"[0-9]{8}", p) for p in hidden)
    ):
        raise BadZipFile()
    seen = set(hidden)
    if len(seen) != len(hidden):
        raise BadZipFile()
    for product in products:
        if not isinstance(product, list) or len(product) != 8:
            raise BadZipFile()
        sku, title, pack, price, old, stock, link, image = product
        if (
            not all(isinstance(s, str) for s in (sku, title, pack, stock, link, image))
            or not re.fullmatch(r"[0-9]{8}", sku)
            or sku in seen
            or not link.startswith(url + "produkt/")
            or not image.startswith(angebote.CDN)
            or any(
                type(n) is not int or not 0 < n < 10000000
                for n in ((price,) if old is None else (price, old))
            )
        ):
            raise BadZipFile()
        seen.add(sku)
        yield f"offers/{sku}.png"


def restore_offers(conn, data, archive):
    if data is None:
        # Legacy ZIPs have no slot. Keep the local shop but never start it implicitly.
        conn.execute(
            "UPDATE offer_slot SET active=0, pos=(SELECT coalesce(max(pos),0)+1 FROM media)"
        )
        return
    conn.execute("UPDATE offer_slot SET pos=:pos,seconds=:seconds,active=:active", data["slot"])
    conn.execute(
        """UPDATE shop.source SET shop=:shop,seller=:seller,success=:success,
                    due=:due,empty_since=:empty_since,error=:error,running=0,rev=rev+1""",
        data["source"],
    )
    conn.execute("DELETE FROM shop.hidden")
    conn.execute("DELETE FROM shop.offers")
    conn.executemany("INSERT INTO shop.hidden VALUES(?)", ((p,) for p in data["hidden"]))
    for product in data["products"]:
        sku = product[0]
        path = f"offers/{sku}.png"
        if archive.getinfo(path).file_size > 6 * 1024**2:
            raise BadZipFile()
        picture = archive.read(path)
        with Image.open(BytesIO(picture), formats=["PNG"]) as img:
            if img.mode != "RGBA" or max(img.size) > 1200:
                raise BadZipFile()
            img.verify()
        conn.execute("INSERT INTO shop.offers VALUES(?,?,?,?,?,?,?,?,?)", (*product, picture))
        conn.execute(
            "INSERT INTO shop.slides VALUES(?,?)", (sku, folien.generate(product, picture))
        )


class Backups:
    def __init__(self, root, limit):
        self.root = root
        self.folder = root / "backups"
        self.folder.mkdir(mode=0o700, exist_ok=True)
        self.limit = limit
        self.lock = Lock()

    def names(self):
        return sorted(
            [p.name for p in self.folder.glob("*.zip") if p.is_file() and not p.is_symlink()],
            reverse=True,
        )

    def prune(self, protect=()):
        if self.limit <= 0:
            return
        files = [
            self.folder / name
            for name in self.names()
            if re.fullmatch(r"\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d_[0-9a-f]{6}\.zip", name)
        ]
        for path in sorted(files, key=lambda p: p.stat().st_mtime_ns, reverse=True)[self.limit :]:
            if path.name not in protect:
                path.unlink()

    def snapshot(self, conn, recovery=False):
        name = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_") + secrets.token_hex(3) + ".zip"
        with workdir(self.root) as tmp:
            stage = Path(tmp)
            target = stage / name
            with ZipFile(target, "w") as archive:
                with catalog(conn, self.root), conn:
                    conn.execute("BEGIN IMMEDIATE")
                    rev = revisions(conn)
                    offers = save_offers(conn, archive, self.root)
                    cfg = settings(conn)
                    items = [dict(r) for r in conn.execute("SELECT * FROM media ORDER BY rowid")]
                    missing = []
                    for filename in filenames(items, cfg):
                        try:
                            os.link(self.root / filename, stage / filename)
                        except FileNotFoundError:
                            if not recovery:
                                raise
                            missing.append(filename)
                require_space(
                    self.root, sum(f.stat().st_size for f in stage.iterdir() if f != target)
                )
                if missing:
                    # The recovery copy remains restorable even if some originals vanished.
                    items = [
                        row for row in items if not set(filenames([row], {})).intersection(missing)
                    ]
                    if cfg["logo"] + ".png" in missing:
                        cfg.update(logo="", visible=False)
                archive.writestr(
                    "data.json",
                    json.dumps(dict(items=items, config=cfg, missing=missing, offers=offers)),
                )
                for filename in filenames(items, cfg):
                    archive.write(stage / filename, filename)
            target.rename(self.folder / name)
        return rev, missing

    def restore(self, conn, name):
        with workdir(self.root) as tmp, ZipFile(self.folder / name) as archive:
            stage = Path(tmp)
            entries = archive.infolist()
            if any(
                e.compress_type != ZIP_STORED
                or e.flag_bits & 1
                or stat.S_ISLNK(e.external_attr >> 16)
                for e in entries
            ):
                raise BadZipFile()
            if archive.getinfo("data.json").file_size > 16 * 1024**2:
                raise BadZipFile()
            data = json.loads(archive.read("data.json"))
            items, cfg = validate(data)
            offers = data.get("offers")
            expected = set(filenames(items, cfg)) | {"data.json"}
            if "offers" in data:
                expected.update(offer_files(offers, items))
            if len(entries) != len(expected) or set(archive.namelist()) != expected:
                raise BadZipFile()
            require_space(self.root, sum(e.file_size for e in entries))
            for filename in filenames(items, cfg):
                dest = stage / filename
                with archive.open(filename) as src, dest.open("xb") as out:
                    shutil.copyfileobj(src, out)
                if dest.suffix == ".mp4":
                    with dest.open("rb") as f:
                        if f.read(12)[4:8] != b"ftyp":
                            raise BadZipFile()
                else:
                    with Image.open(dest, formats=["JPEG", "PNG"]) as img:
                        img.verify()
            for item in items:
                thumbnail(stage, item["id"])
            rev, missing = self.snapshot(conn, recovery=True)
            with catalog(conn, self.root), file_transaction(self.root, conn) as (remove, install):
                if revisions(conn) != rev:
                    raise ValueError("Zwischenzeitliche Änderung. Bitte erneut versuchen.")
                old = conn.execute("SELECT * FROM media").fetchall()
                for filename in filenames(old, settings(conn), thumbs=True):
                    remove(filename)
                for file in stage.iterdir():
                    install(file)
                conn.execute("DELETE FROM media")
                conn.executemany(
                    "INSERT INTO media(id,title,pos,seconds,active,kind,pages) VALUES "
                    "(:id,:title,:pos,:seconds,:active,:kind,:pages)",
                    items,
                )
                restore_offers(conn, offers, archive)
                cfg.update(reload=secrets.token_hex(8), black=False, paused=False)
                store(conn, cfg)
        return missing
