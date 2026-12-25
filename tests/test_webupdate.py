"""Simulate the socket protocol and web forms without executing any installer."""
import fcntl
import json
from pathlib import Path
import socket
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import URLError

from deploy import update


class WebUpdateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.state = base / "status.json"
        self.lock = base / "lock"
        self.config = base / "config.py"
        self.config.write_text('VERSION = "0.8.1"')
        paths = patch.multiple(update, STATE=self.state, LOCK=self.lock, INSTALLED=self.config)
        paths.start()
        self.addCleanup(paths.stop)
        self.offer = dict(target="0.9.0", digest="sha256:" + "1"*64,
                          notes="Test", url="https://example.org")
        self.action = "install 0.9.0 " + self.offer["digest"]

    def send(self, command):
        client, server = socket.socketpair()
        with client, server:
            client.sendall((command+"\n").encode())
            update.serve(server)
            return client.recv(32)

    def test_damaged_status(self):
        import operations

        with patch.object(operations, "UPDATE_STATE", self.state):
            for bad in ("[", "[]", '{"phase":"available","target":"bad"}',
                        '{"phase":"checking","worker":null}'):
                self.state.write_text(bad)
                self.assertNotEqual(operations.software_status().get("phase"), "available")
                with patch.object(update, "latest", return_value=None):
                    self.assertEqual(self.send("check"), b"OK\n")
                self.assertEqual(json.loads(self.state.read_text())["phase"], "current")

    def test_pinned_release(self):
        with patch.object(update, "latest", return_value=self.offer) as fetch, \
                patch.object(update, "apply_release") as apply:
            self.assertEqual(self.send("install /tmp/other"), b"INVALID\n")
            self.assertEqual(self.send(self.action), b"INVALID\n")
            fetch.assert_not_called()
            self.assertEqual(self.send("check"), b"OK\n")
            self.assertEqual(json.loads(self.state.read_text())["phase"], "available")
            fetch.return_value = dict(self.offer, digest="sha256:"+"2"*64)
            self.send(self.action)
            apply.assert_not_called()
            self.assertEqual(self.send(self.action), b"INVALID\n")
            fetch.return_value = None
            self.send("check")
            self.assertEqual(json.loads(self.state.read_text())["phase"], "current")

    def test_lock_and_offline(self):
        with self.lock.open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assertEqual(self.send("check"), b"BUSY\n")
        with patch.object(update, "latest", side_effect=URLError("offline")):
            self.send("check")
            self.assertIn("GitHub nicht erreichbar", json.loads(self.state.read_text())["error"])

    def test_recovery_and_success(self):
        def simulate(offer, report):
            report("backup")
            report("restored")
            raise RuntimeError("simulated failure")

        with patch.object(update, "latest", return_value=self.offer), \
                patch.object(update, "apply_release", side_effect=simulate) as apply:
            self.send("check")
            self.send(self.action)
            self.assertIn("wiederhergestellt", json.loads(self.state.read_text())["error"])
            apply.side_effect = lambda *args: self.config.write_text('VERSION = "0.9.0"')
            self.send("check")
            self.send(self.action)
            self.assertEqual(json.loads(self.state.read_text())["phase"], "done")
            self.assertEqual(self.send(self.action), b"INVALID\n")

    def test_authenticated_web_and_socket(self):
        from app import create_app
        import operations
        root = self.state.parent
        app = create_app(str(root))
        app.testing = True
        pwd = app.test_cli_runner().invoke(args=["init"]).output.strip()
        client = app.test_client()
        self.assertEqual(client.post("/software").status_code, 302)
        client.get("/login")
        with client.session_transaction() as session:
            token = session["token"]
        client.post("/login", data=dict(token=token, password=pwd))
        with client.session_transaction() as session:
            token = session["token"]
        self.assertEqual(client.post("/software", data={"action":"check"}).status_code, 403)

        def post(action, **kw):
            return client.post("/software", data=dict(action=action, token=token, **kw))

        path = root / "update.sock"
        with socket.socket(socket.AF_UNIX) as sock, \
                patch.multiple(operations, VERSION="0.8.1", UPDATE_STATE=self.state, UPDATE_SOCKET=path), \
                patch.object(update, "latest", return_value=self.offer) as fetch, \
                patch.object(update, "apply_release") as apply:
            sock.bind(str(path))
            sock.listen()
            sock.settimeout(4)
            self.assertIn("Software-Update", client.get("/system").text)
            self.assertEqual(post("install").status_code, 409)
            self.assertEqual(post("arbitrary").status_code, 400)
            fetch.assert_not_called()

            def worker():
                with sock.accept()[0] as conn:
                    update.serve(conn)

            def submit(action, **kw):
                thread = threading.Thread(target=worker)
                thread.start()
                self.assertEqual(post(action, **kw).status_code, 202)
                thread.join(5)
                self.assertFalse(thread.is_alive())

            submit("check")
            info = client.get("/status?metrics=1").json["software"]
            self.assertEqual(info["target"], "0.9.0")
            self.assertEqual(post("install", target=info["target"], digest="wrong").status_code, 409)
            apply.assert_not_called()
            apply.side_effect = lambda *args: self.config.write_text('VERSION = "0.9.0"')
            submit("install", target=info["target"], digest=info["digest"])
            apply.assert_called_once()
            self.assertEqual(client.get("/status?metrics=1").json["software"]["phase"], "done")
