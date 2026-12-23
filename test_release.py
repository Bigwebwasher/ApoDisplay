"""Regression cases for the 0.6 release. All data lives in TemporaryDirectory."""

import json
import sqlite3
import time
import unittest
from io import BytesIO
from pathlib import Path
from threading import Event, Thread
from unittest.mock import patch
from zipfile import ZipFile

from PIL import Image

import test_app
from app import create_app
from backup import Backups
from config import IDLE_SECONDS, LOGIN_LIMIT


class ReleaseTest(unittest.TestCase):
    setUp = test_app.DisplayTest.setUp
    ids = test_app.DisplayTest.ids
    post = test_app.DisplayTest.post

    @property
    def root(self):
        return Path(self.folder)

    def form(self, url, **data):
        with self.client.session_transaction() as sess:
            data["token"] = sess["token"]
        return self.client.post(url, data=data)

    def picture(self, pdf=False):
        data = BytesIO()
        img = Image.new("RGB", (1400, 800), "green")
        if pdf:
            img.save(data, "PDF", save_all=True, append_images=[img, img])
        else:
            img.save(data, "PNG")
        data.seek(0)
        return data, "flyer.pdf" if pdf else "bild.png"

    def add(self, pdf=False):
        self.post("/upload", image=self.picture(pdf))
        uid = self.ids()[0]
        self.post("/mediathek/" + uid, action="add")
        self.post("/change/" + uid, action="toggle")
        return uid

    def backup(self):
        self.post("/system", action="backup")
        return max((self.root / "backups").glob("*.zip"), key=lambda f: f.stat().st_mtime_ns)

    def test_delete_live_pdf(self):
        uid = self.add(True)
        self.assertEqual(len(list(self.root.glob(uid + "*"))), 4)
        backup = self.backup()
        self.post("/mediathek/" + uid, action="delete", listed="yes")
        self.assertTrue(backup.is_file())
        self.assertFalse(list(self.root.glob(uid + "*")))
        self.assertFalse(list(self.root.glob(".removed-*")))
        self.assertEqual(self.viewer.get("/playlist").json, [])
        self.assertEqual(self.ids(), [])

    def test_rollback_failed_delete(self):
        uid = self.add(True)
        original = Path.replace

        def fail_second(path, dest):
            if path.name == uid + "-2.jpg":
                raise OSError("Simulated disk failure")
            return original(path, dest)

        with patch.object(Path, "replace", fail_second):
            self.post("/mediathek/" + uid, action="delete", listed="yes")
        self.assertEqual(self.ids(), [uid])
        self.assertEqual(len(list(self.root.glob(uid + "*"))), 4)
        self.assertEqual(len(self.viewer.get("/playlist").json), 3)

    def test_recovery_missing_and_obsolete(self):
        uid = self.add()
        good = self.backup()
        other = self.add()
        (self.root / (uid + ".jpg")).unlink()
        self.post("/system", action="restore", name=good.name)
        self.assertEqual(self.ids(), [uid])
        self.assertTrue((self.root / (uid + ".jpg")).is_file())
        self.assertFalse(list(self.root.glob(other + "*")))
        self.assertEqual(len(list(good.parent.glob("*.zip"))), 2)

    def test_maintenance(self):
        uid = self.add()
        keep = self.root / "custom.jpg"
        keep.touch()
        orphan = self.root / ("b" * 32 + ".mp4")
        orphan.touch()
        old = self.root / (uid + ".jpg")
        old.rename(self.root / (".removed-" + old.name))
        thumb = self.root / (uid + "-thumb.jpg")
        thumb.unlink()
        create_app(self.folder)
        self.assertTrue(keep.exists() and old.exists() and thumb.exists())
        self.assertFalse(orphan.exists())

    def test_zip_validation(self):
        uid = self.add()
        path = self.backup()
        with ZipFile(path, "a") as z:
            z.writestr("unexpected.txt", "not part of this backup")
        self.post("/system", action="restore", name=path.name)
        self.assertIn("fehlgeschlagen", self.client.get("/system").text)
        self.assertEqual(self.ids(), [uid])
        self.assertFalse((self.root / "unexpected.txt").exists())

    def test_backup_retention(self):
        self.backup()
        self.backup()
        self.backup()
        backups = Backups(self.root, 2)
        backups.prune()
        self.assertEqual(len(backups.names()), 2)

    def test_control_while_archiving(self):
        self.add()
        started, release = Event(), Event()
        original = ZipFile.write

        def wait_for_control(*args, **kwargs):
            started.set()
            release.wait(8)
            return original(*args, **kwargs)

        backups = Backups(self.root, 0)
        completed = []

        def save():
            conn = sqlite3.connect(self.root / "display.db")
            conn.row_factory = sqlite3.Row
            try:
                completed.append(backups.snapshot(conn))
            finally:
                conn.close()

        with patch.object(ZipFile, "write", wait_for_control):
            worker = Thread(target=save)
            worker.start()
            try:
                self.assertTrue(started.wait(3))
                start = time.monotonic()
                self.post("/bildschirm", action="black")
                self.assertLess(time.monotonic() - start, 2)
                self.assertTrue(self.viewer.get("/state").json["black"])
            finally:
                release.set()
                worker.join()
        self.assertEqual(len(completed), 1)

    def test_logo_replacement(self):
        for _ in range(3):
            self.post(
                "/bildschirm",
                action="design",
                corner="tl",
                size="10",
                effect="fade",
                logo=self.picture(),
                visible="on",
            )
        self.assertEqual(len(list(self.root.glob("*.png"))), 1)

    def test_space(self):
        with patch("storage.shutil.disk_usage") as disk:
            disk.return_value.free = 1
            self.post("/upload", image=self.picture())
        self.assertIn("Zu wenig Speicherplatz", self.client.get("/mediathek").text)
        self.assertEqual(self.ids(), [])

    def test_cache_and_privacy(self):
        uid = self.add()
        with self.client.get("/thumb/" + uid) as thumb:
            self.assertLessEqual(Image.open(BytesIO(thumb.data)).width, 480)
        self.assertEqual(self.viewer.get("/thumb/" + uid).status_code, 302)
        with self.viewer.get("/image/" + uid) as img:
            headers = {"If-None-Match": img.headers["ETag"]}
        with self.viewer.get("/image/" + uid, headers=headers) as res:
            self.assertEqual(res.status_code, 304)
        self.post("/change/" + uid, action="toggle")
        self.assertEqual(self.viewer.get("/image/" + uid, headers=headers).status_code, 404)

    def test_version(self):
        self.add(True)
        version = self.viewer.get("/state").json["version"]
        headers = {"X-Display-Version": version, "X-ApoDisplay": "player"}
        r = self.viewer.get("/state", headers=headers)
        self.assertEqual((r.status_code, r.data), (204, b""))
        self.post("/bildschirm", action="black")
        self.assertTrue(self.viewer.get("/state", headers=headers).json["black"])

    def test_login_limit(self):
        self.post("/logout")
        self.client.get("/login")
        for _ in range(LOGIN_LIMIT):
            self.assertEqual(self.form("/login", password="wrong").status_code, 200)
        self.assertEqual(self.form("/login", password="wrong").status_code, 429)

    def test_idle(self):
        with self.client.session_transaction() as sess:
            old = sess["last"] = int(time.time()) - 100
        self.client.get("/status")
        with self.client.session_transaction() as sess:
            self.assertEqual(sess["last"], old)
            sess["last"] -= IDLE_SECONDS
        self.assertEqual(self.client.get("/").status_code, 302)
