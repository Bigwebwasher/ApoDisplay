"""Installer checks using disposable paths and simulated GitHub responses."""
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import unittest
from unittest.mock import patch

from deploy import build, kiosk, setup, update


class InstallerTest(unittest.TestCase):
    def test_pointer_once(self):
        with patch.object(kiosk, "Thread") as thread:
            self.assertIs(kiosk.park_once(), False)
            thread.assert_called_once_with(target=kiosk.park_pointer, daemon=True)
            thread.return_value.start.assert_called_once_with()
        with patch("subprocess.run") as run:
            kiosk.park_pointer()
            run.assert_called_once_with(["/usr/bin/wlrctl", "pointer", "move", "10000", "10000"],
                                        check=True, timeout=3, stdin=subprocess.DEVNULL)

    def test_pointer_failure_is_nonfatal(self):
        for error in (FileNotFoundError(), subprocess.TimeoutExpired("wlrctl", 3),
                      subprocess.CalledProcessError(1, "wlrctl")):
            with patch("subprocess.run", side_effect=error), patch("sys.stderr", new_callable=StringIO) as log:
                kiosk.park_pointer()
                self.assertIn("Mauszeiger", log.getvalue())

    def test_kiosk_cursor(self):
        import struct
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "icons"
            kiosk.prepare_cursor(root)
            kiosk.prepare_cursor(root)
            for theme in ("default", "left_ptr"):
                for name in ("default", "left_ptr", "arrow"):
                    data = (root / theme / "cursors" / name).read_bytes()
                    self.assertEqual(data[:4], b"Xcur")
                    offset = struct.unpack_from("<I", data, 24)[0]
                    self.assertEqual(struct.unpack_from("<II", data, offset + 16), (1, 1))
                    self.assertEqual(data[offset + 36:], bytes(4))

    def test_backup_same_names_and_rollback(self):
        with TemporaryDirectory() as tmp, patch.object(setup, "BACKUPS", Path(tmp) / "backups"):
            data = Path(tmp) / "data/apodisplay"
            cli = Path(tmp) / "bin/apodisplay"
            added = Path(tmp) / "new"
            data.mkdir(parents=True)
            cli.parent.mkdir()
            (data / "password").write_text("before")
            cli.write_text("command")
            files = [data, cli, added]
            saved = setup.snapshot(files)
            (data / "password").write_text("after")
            cli.write_text("broken")
            added.touch()
            setup.restore(saved, files)
            self.assertEqual(list(data.iterdir()), [data / "password"])
            self.assertEqual((data / "password").read_text(), "before")
            self.assertEqual(cli.read_text(), "command")
            self.assertFalse(added.exists())

    def test_lean_dependencies(self):
        with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 1, "")), \
                patch.object(setup, "call") as call:
            for with_kiosk in (False, True):
                call.reset_mock()
                setup.packages(with_kiosk, False)
                args = call.call_args.args
                self.assertEqual(call.call_count, 2)
                self.assertEqual(args[:4], ("apt-get", "install", "-y", "--no-install-recommends"))
                self.assertIn("ffmpeg", args)
                self.assertNotIn("gstreamer1.0-plugins-bad", args)
                for name in ("wlrctl", "gstreamer1.0-libav", "gstreamer1.0-plugins-good",
                             "gstreamer1.0-plugins-base", "gir1.2-webkit-6.0"):
                    self.assertEqual(name in args, with_kiosk)

    def test_retention_only_completed_updates(self):
        with TemporaryDirectory() as tmp, patch.object(setup, "BACKUPS", Path(tmp)):
            root = Path(tmp)
            legacy = root / "update-00000000"
            legacy.mkdir()
            failed = root / "update-00000001"
            (failed / "failed").mkdir(parents=True)
            (failed / ".apodisplay-success").write_text("1")
            manual = root / "manual.zip"
            manual.write_bytes(b"keep")
            link = root / "update-00000002"
            link.symlink_to(legacy)
            invalid = root / "update-00000003"
            invalid.mkdir()
            (invalid / ".apodisplay-success").write_bytes(b"\xff")
            folders = []
            for _ in range(4):
                folders.append(setup.snapshot([manual]))
                setup.retain_backups(folders[-1])
            self.assertEqual([x.exists() for x in folders], [False, False, True, True])
            self.assertTrue(all(x.exists() for x in (legacy, failed, link, invalid)))
            self.assertEqual(manual.read_bytes(), b"keep")
            with patch("shutil.rmtree", side_effect=OSError("test")), patch("sys.stderr"):
                latest = setup.snapshot([manual])
                setup.retain_backups(latest)
            self.assertTrue(latest.exists())
            self.assertTrue(folders[-1].exists())

    def test_failed_verification_preserves_previous_backups(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            app, data = root / "app", root / "data"
            app.mkdir()
            data.mkdir()
            (app / "config.py").write_text('VERSION = "0.8.3"')
            (data / "password").write_text("unchanged")
            (data / "display.db").touch()
            with patch.multiple(setup, APP=app, DATA=data, UNITS=root, BACKUPS=root / "copies"), \
                    patch.object(setup, "paths", return_value=[app, data]), \
                    patch.object(setup, "platform_check"), patch.object(setup, "packages"), \
                    patch.object(setup, "active", return_value=False), patch.object(setup, "call"), \
                    patch.object(setup, "verify", side_effect=RuntimeError("test")), \
                    patch.object(setup, "retain_backups") as prune, patch("subprocess.run"), \
                    patch("subprocess.check_output", return_value=b"1 test"):
                with self.assertRaisesRegex(RuntimeError, "test"):
                    setup.install(setup.argparse.Namespace(expected=None, web_only=True, offline=True))
                prune.assert_not_called()

    def test_web_retry(self):
        for recovery in (True, False):
            with self.subTest(recovery=recovery), patch.object(setup, "build_opener") as opener, \
                    patch.object(setup, "call") as call, patch.object(setup, "active", return_value=True) as active, \
                    patch("time.sleep"):
                http = opener.return_value
                def respond(*args, **kwargs):
                    if not call.called or not recovery:
                        raise TimeoutError
                    return BytesIO(b'{"items": []}')

                http.open.side_effect = respond
                if recovery:
                    setup.verify(False)
                    active.assert_called_once_with(setup.WEB)
                else:
                    with self.assertRaisesRegex(RuntimeError, "Webdienst"):
                        setup.verify(False)
                call.assert_called_once_with("systemctl", "restart", setup.WEB)

    def test_kiosk_failure_does_not_restart_web(self):
        with patch.object(setup, "build_opener"), patch.object(setup, "call") as call, \
                patch.object(setup, "active", return_value=True), patch("time.sleep"), \
                patch("json.load", return_value={"items": []}), patch("subprocess.check_output", return_value="0"):
            with self.assertRaisesRegex(RuntimeError, "Lokale Anzeige"):
                setup.verify(True)
            call.assert_not_called()

    def test_platform(self):
        with patch("platform.freedesktop_os_release", return_value={"ID":"ubuntu", "VERSION_ID":"26.04"}), \
                patch.object(Path, "is_dir", return_value=True), patch("subprocess.check_output") as arch:
            for name in ("amd64", "arm64"):
                arch.return_value = name
                setup.platform_check()
            arch.return_value = "i386"
            with self.assertRaises(ValueError):
                setup.platform_check()

    def test_offline_missing_packages(self):
        with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 1, "")) as run:
            with self.assertRaisesRegex(ValueError, "Offline"):
                setup.packages(True, True)
            self.assertTrue(all(c.args[0][0] == "dpkg-query" for c in run.call_args_list))

    def test_update_policy(self):
        payload = b"test installer"
        asset = dict(name="install.sh", digest="sha256:" + sha256(payload).hexdigest(),
                     browser_download_url=f"https://github.com/{update.REPO}/releases/download/v0.10.0/install.sh")
        release = dict(draft=False, prerelease=False, tag_name="v0.10.0", assets=[asset])
        with patch.object(update, "local_version", return_value="0.8.0"), \
                patch.object(update, "download") as fetch, patch("os.geteuid", return_value=0), \
                patch("subprocess.run") as run:
            fetch.side_effect = [json.dumps(release)]
            update.update(True)
            for tag in ("v0.8.0", "v0.7.9"):
                fetch.side_effect = [json.dumps(dict(release, tag_name=tag))]
                update.update(False)
            for bad in (dict(release, prerelease=True), dict(release, draft=True),
                        dict(release, assets=[]), dict(release, assets=[dict(asset, digest=None)]),
                        dict(release, assets=[dict(asset, browser_download_url="https://example.org/")])):
                fetch.side_effect = [json.dumps(bad)]
                with self.assertRaises(ValueError):
                    update.update(False)
            fetch.side_effect = [json.dumps(release), b"corrupt"]
            with self.assertRaises(ValueError):
                update.update(False)
            run.assert_not_called()
            fetch.side_effect = [json.dumps(release), payload]
            update.update(False)
            self.assertEqual(run.call_args.args[0][-2:], ["--expected", "0.10.0"])

    def test_release_entrypoint(self):
        # Exercise the real pipe and archive with a harmless stand-in for setup.
        with TemporaryDirectory() as tmp, patch.object(build, "ROOT", Path(tmp)), \
                patch.object(build, "FILES", ["install.sh"]):
            Path(tmp, "install.sh").write_text('echo "args: $*"\n')
            script = build.build()
        stub = 'sudo() { echo requested; shift; "$@"; }\n'
        for uid in (0, 1000):
            result = subprocess.run(["bash", "-s", "--", "--offline", "--web-only"],
                                    input=stub + script.replace("EUID", str(uid)),
                                    capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout.count("requested"), int(uid != 0))
            self.assertIn("args: --offline --web-only", result.stdout)
        refused = subprocess.run(["bash"], input='sudo() { return 7; }\n' +
                                 script.replace("EUID", "1000"), capture_output=True, text=True)
        self.assertEqual(refused.returncode, 7)
        self.assertNotIn("args:", refused.stdout)

    def test_installer_integrity(self):
        script = build.build()
        self.assertEqual(script, build.build())
        damaged = script.replace("H4sI", "H4sJ", 1)
        self.assertNotEqual(script, damaged)
        result = subprocess.run(["bash", "-s", "--", "--help"], input=damaged.replace("EUID", "0"),
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("package.tgz", result.stdout + result.stderr)
