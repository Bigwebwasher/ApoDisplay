import unittest
from unittest.mock import patch
import re
import subprocess
from tempfile import TemporaryDirectory
from io import BytesIO
from PIL import Image
from app import create_app


class DisplayTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = tmp.name
        app = create_app(tmp.name)
        app.testing = True
        self.client = app.test_client()
        self.viewer = app.test_client()
        self.pwd = pwd = app.test_cli_runner().invoke(args=["init"]).output.strip()
        self.client.get("/login")
        self.post("/login", password=pwd)
        self.assertEqual(self.client.get("/").status_code, 200)

    def post(self, url, **data):
        with self.client.session_transaction() as session:
            data["token"] = session["token"]
        self.assertEqual(self.client.post(url, data=data).status_code, 302)

    def test_empty_playlist_and_options(self):
        import config
        page = self.client.get("/").text
        self.assertIn('data-kind="offers"', page)
        self.assertNotIn("Noch keine Medien", page)
        self.assertIn(f'max="{config.MAX_SECONDS}"', page)
        self.assertEqual(self.viewer.get("/state").json["items"], [])
        self.assertIn(f'data-limit="{config.UPLOAD_MIB}"', self.client.get("/mediathek").text)
        design = self.client.get("/bildschirm").text
        for value in (*config.EFFECTS, *config.CORNERS, *config.SIZES):
            self.assertIn(f'<option value="{value}"', design)

    def test_session_after_clock_reset(self):
        with self.client.session_transaction() as session:
            session["last"] += 86400
        self.assertEqual(self.client.get("/system").status_code, 302)

    @patch("operations.kiosk_command")
    def test_kiosk_access(self, command):
        self.assertEqual(self.viewer.post("/kiosk", data={"action": "stop"}).status_code, 302)
        self.assertEqual(self.client.post("/kiosk", data={"action": "stop"}).status_code, 403)
        with self.client.session_transaction() as session:
            token = session["token"]
        for invalid in ("stop other", "restart\nstop", "autostart", "status"):
            res = self.client.post("/kiosk", data={"token": token, "action": invalid})
            self.assertEqual(res.status_code, 400)
        command.assert_not_called()
        for action in ("stop", "start", "restart", "autostart off", "autostart on"):
            self.post("/kiosk", action=action)
            command.assert_called_with(action)
        self.assertEqual(command.call_count, 5)

    @patch("operations.kiosk_status")
    def test_kiosk_panel(self, status):
        status.return_value = None
        self.assertNotIn('id="kiosk"', self.client.get("/bildschirm").text)
        status.return_value = {"active": "inactive", "enabled": False}
        self.assertIn('value="autostart on"', self.client.get("/bildschirm").text)
        self.assertEqual(self.client.get("/status?kiosk=1").json["kiosk"], status.return_value)

    def test_auth(self):
        self.assertEqual(self.viewer.get("/").status_code, 302)
        self.assertEqual(self.client.post("/upload").status_code, 403)
        self.post("/logout")
        self.client.get("/login")
        with self.client.session_transaction() as session:
            data = dict(password="wrong", token=session["token"])
        self.assertIn("stimmt nicht", self.client.post("/login", data=data).text)
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_images(self):
        self.post("/upload", image=(BytesIO(b"bad"), "invalid.jpg"))
        for name in ["a", "b"]:
            data = BytesIO()
            Image.new("RGB", (16, 16)).save(data, "PNG")
            data.seek(0)
            self.post("/upload", image=(data, name + ".png"))
        a, b = self.ids()
        self.assertEqual(self.viewer.get("/image/" + a).status_code, 404)
        for uid in [a, b]:
            self.post("/mediathek/" + uid, action="add")
            self.post("/change/" + uid, action="toggle")
        self.post("/change/" + b, action="up")
        self.post("/change/" + b, action="duration", seconds=7)
        self.assertEqual(
            self.viewer.get("/playlist").json, [dict(id=b, seconds=7), dict(id=a, seconds=10)]
        )
        with self.viewer.get("/image/" + a) as response:
            self.assertEqual(response.status_code, 200)
        self.post("/change/" + a, action="remove")
        self.assertIn(a, self.ids())
        self.post("/mediathek/" + a, action="delete")
        self.assertNotIn(a, self.ids())
        self.assertEqual(len(self.viewer.get("/playlist").json), 1)

    def test_concurrent_edits(self):
        data = BytesIO()
        Image.new("RGB", (16, 16)).save(data, "PNG")
        data.seek(0)
        self.post("/upload", image=(data, "test.png"))
        self.post("/mediathek/" + self.ids()[0], action="add")
        page = self.client.get("/").text
        uid = self.ids()[0]
        version = re.search('data-revision="(.*?)"', page)[1]
        with self.client.session_transaction() as session:
            form = dict(action="toggle", revision=version, token=session["token"])
        path = "/change/" + uid
        self.assertNotEqual(self.client.post(path, data=form).json["revision"], version)
        self.assertEqual(self.client.post(path, data=form).status_code, 409)
        self.assertEqual(self.viewer.get("/playlist").json, [dict(id=uid, seconds=10)])

    def ids(self):
        return re.findall('data-id="(.*?)"', self.client.get("/mediathek").text)

    def test_pdf(self):
        data = BytesIO()
        Image.new("RGB", (100, 80), "red").save(
            data, "PDF", save_all=True, append_images=[Image.new("RGB", (100, 80), "blue")]
        )
        data.seek(0)
        self.post("/upload", image=(data, "Flyer.pdf"))
        (uid,) = self.ids()
        self.assertNotIn(uid, self.client.get("/").text)
        self.post("/mediathek/" + uid, action="add")
        self.assertEqual(self.viewer.get("/image/" + uid + "-2").status_code, 404)
        self.post("/change/" + uid, action="duration", seconds=3)
        self.post("/change/" + uid, action="toggle")
        self.assertEqual(
            self.viewer.get("/playlist").json,
            [dict(id=uid, seconds=3), dict(id=uid + "-2", seconds=3)],
        )
        with self.viewer.get("/image/" + uid + "-2") as response:
            self.assertEqual(response.status_code, 200)
        self.post("/mediathek/" + uid, action="delete")
        self.assertEqual(self.ids(), [uid])

    def test_video(self):
        clip = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=25",
                "-t",
                "2",
                "-c:v",
                "libvpx",
                "-f",
                "webm",
                "-",
            ]
        )
        self.post("/upload", image=(BytesIO(clip), "Film.webm"))
        (uid,) = self.ids()
        self.assertEqual(self.viewer.get("/video/" + uid).status_code, 404)
        self.post("/mediathek/" + uid, action="add")
        self.post("/change/" + uid, action="toggle")
        self.assertEqual(self.viewer.get("/playlist").json, [dict(id=uid, seconds=2, video=True)])
        with self.viewer.get("/video/" + uid, headers={"Range": "bytes=0-31"}) as response:
            self.assertEqual(response.status_code, 206)
            self.assertEqual(len(response.data), 32)
        self.post("/change/" + uid, action="remove")
        self.assertEqual(self.viewer.get("/video/" + uid).status_code, 404)
        self.post("/mediathek/" + uid, action="add")
        self.post("/mediathek/" + uid, action="delete", listed="yes")
        from pathlib import Path

        self.assertFalse(list(Path(self.folder).glob(uid + "*")))

    def test_invalid_uploads(self):
        self.assertEqual(self.viewer.get("/mediathek").status_code, 302)
        for name in ("bad.pdf", "bad.mp4", "bad.jpg"):
            self.post("/upload", image=(BytesIO(b"broken"), name))
        self.assertEqual(self.ids(), [])

    def test_existing_database(self):
        import sqlite3
        from pathlib import Path

        with TemporaryDirectory() as folder:
            db = sqlite3.connect(Path(folder) / "display.db")
            with db:
                db.execute(
                    "CREATE TABLE media(id TEXT PRIMARY KEY, title TEXT, pos INTEGER, seconds INTEGER, active INTEGER)"
                )
                db.execute("INSERT INTO media VALUES ('old','Alt',1,12,1)")
            db.close()
            for _ in range(2):
                updated = create_app(folder).test_client()
                self.assertEqual(updated.get("/playlist").json, [dict(id="old", seconds=12)])

    def test_control(self):
        self.assertEqual(self.viewer.get("/status").status_code, 302)
        for page in ["/system", "/bildschirm", "/status?metrics=1"]:
            self.assertEqual(self.client.get(page).status_code, 200)
        for action in ["pause", "black", "show", "resume"]:
            self.post("/bildschirm", action=action)
            state = self.viewer.get("/state").json
            self.assertEqual(state["black"], action == "black")
            self.assertEqual(state["paused"], action != "resume")
        logo = BytesIO()
        Image.new("RGBA", (60, 30), "green").save(logo, "PNG")
        logo.seek(0)
        self.post(
            "/bildschirm",
            action="design",
            effect="slide",
            visible="on",
            size="10",
            corner="bl",
            logo=(logo, "logo.png"),
        )
        state = self.viewer.get("/state").json
        self.assertEqual(state["effect"], "slide")
        with self.viewer.get("/logo/" + state["logo"]) as res:
            self.assertEqual(res.status_code, 200)
        self.post("/bildschirm", action="design", effect="none", size="10", corner="br")
        self.assertEqual(self.viewer.get("/logo/" + state["logo"]).status_code, 404)

    def test_backup(self):
        data = BytesIO()
        Image.new("RGB", (16, 16)).save(data, "PNG")
        data.seek(0)
        self.post("/upload", image=(data, "test.png"))
        (uid,) = self.ids()
        self.post("/system", action="backup")
        name = re.search('name="name" value="(.*?)"', self.client.get("/system").text)[1]
        self.assertEqual(self.viewer.get("/sicherung/" + name).status_code, 302)
        self.post("/mediathek/" + uid, action="delete")
        self.post("/system", action="restore", name=name)
        self.assertEqual(self.ids(), [uid])
        with self.client.get("/image/" + uid) as res:
            self.assertEqual(res.status_code, 200)

    def test_change_password(self):
        self.viewer.get("/login")
        with self.viewer.session_transaction() as sess:
            token = sess["token"]
        self.viewer.post("/login", data=dict(password=self.pwd, token=token))
        self.assertEqual(self.viewer.get("/").status_code, 200)
        self.assertIn('minlength="10"', self.client.get("/system").text)
        new = "Test12345!"
        short = new[:-1]
        self.post("/passwort", current=self.pwd, new=short, repeat=short)
        self.assertIn("mindestens 10 Zeichen lang sein", self.client.get("/system").text)
        self.post("/passwort", current="wrong", new=new, repeat=new)
        self.assertEqual(self.viewer.get("/").status_code, 200)
        self.post("/passwort", current=self.pwd, new=new, repeat=new)
        self.assertEqual(self.viewer.get("/").status_code, 302)
        self.client.get("/login")
        self.post("/login", password=new)
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_clear_logs(self):
        from pathlib import Path

        root = Path(self.folder)
        log = root / "errors.log"
        archives = [root / "errors.log.1", root / "errors.log.2"]
        for path in [log, *archives]:
            path.write_text("Testfehler")
        page = self.client.get("/system").text
        self.assertIn("Testfehler", page)
        self.assertNotIn("<h2>Rechner</h2>", page)
        form = dict(action="clear_logs")
        self.assertEqual(self.viewer.post("/system", data=form).status_code, 302)
        self.assertEqual(self.client.post("/system", data=form).status_code, 403)
        self.assertEqual(log.read_text(), "Testfehler")
        with log.open("a") as stream:
            self.post("/system", **form)
            self.assertEqual(log.read_text(), "")
            self.assertFalse(any(path.exists() for path in archives))
            stream.write("Neuer Fehler")
        self.assertIn("Neuer Fehler", self.client.get("/system").text)
        for action in ["reboot", "poweroff"]:
            with self.client.session_transaction() as session:
                data = dict(action=action, token=session["token"])
            self.assertEqual(self.client.post("/system", data=data).status_code, 400)

    def test_signature_only_on_system_page(self):
        self.assertIn("Made by Alex", self.client.get("/system").text)
        for path in ("/", "/mediathek", "/bildschirm", "/display", "/login"):
            self.assertNotIn("Made by Alex", self.client.get(path).text)
        self.assertNotIn("Made by Alex", self.viewer.get("/system", follow_redirects=True).text)

    def test_move(self):
        for name in "abcd":
            data = BytesIO()
            Image.new("RGB", (16, 16)).save(data, "PNG")
            data.seek(0)
            self.post("/upload", image=(data, name + ".png"))
        a, b, c, d = self.ids()
        for uid in (a, b, c, d):
            self.post("/mediathek/" + uid, action="add")
            if uid != b:
                self.post("/change/" + uid, action="toggle")

        def move(uid, index, revision):
            with self.client.session_transaction() as session:
                data = dict(
                    token=session["token"], action="move", position=index, revision=revision
                )
            return self.client.post("/change/" + uid, data=data)

        def order():
            return re.findall('data-id="(.*?)"', self.client.get("/").text)

        version = re.search('data-revision="(.*?)"', self.client.get("/").text)[1]
        for index in (-1, 5, "bad"):
            self.assertEqual(move(a, index, version).status_code, 400)
        updated = move(a, 4, version).json["revision"]
        self.assertEqual(order(), ["offers", b, c, d, a])
        self.assertEqual([x["id"] for x in self.viewer.get("/playlist").json], [c, d, a])
        self.assertEqual(move(a, 0, version).status_code, 409)
        self.assertEqual(move(a, 0, updated).status_code, 200)
        self.assertEqual(order(), [a, "offers", b, c, d])
