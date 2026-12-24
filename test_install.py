"""Installer checks using disposable paths and simulated GitHub responses."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import unittest
from unittest.mock import patch

from deploy import build, setup, update


class InstallerTest(unittest.TestCase):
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
