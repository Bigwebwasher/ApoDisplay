"""Local snapshots. Pin immutable files briefly, then stream outside SQLite."""

import json
import os
import re
import secrets
import shutil
import stat
from datetime import datetime
from pathlib import Path
from threading import Lock
from zipfile import ZipFile, ZIP_STORED, BadZipFile

from PIL import Image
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
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                rev = version(conn)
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
            require_space(self.root, sum(f.stat().st_size for f in stage.iterdir()))
            if missing:
                # The recovery copy remains restorable even if some originals vanished.
                items = [
                    row for row in items if not set(filenames([row], {})).intersection(missing)
                ]
                if cfg["logo"] + ".png" in missing:
                    cfg.update(logo="", visible=False)
            target = stage / name
            with ZipFile(target, "w") as archive:
                archive.writestr(
                    "data.json", json.dumps(dict(items=items, config=cfg, missing=missing))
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
            items, cfg = validate(json.loads(archive.read("data.json")))
            expected = set(filenames(items, cfg)) | {"data.json"}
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
            with file_transaction(self.root, conn) as (remove, install):
                if version(conn) != rev:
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
                cfg.update(reload=secrets.token_hex(8), black=False, paused=False)
                store(conn, cfg)
        return missing
