"""Explicit release checks only. Also used by the local installer."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

REPO = "Bigwebwasher/ApoDisplay"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
INSTALLED = Path("/opt/apodisplay/app/config.py")
LIMIT = 16 * 1024 * 1024


def version(text):
    if not re.fullmatch(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", text):
        raise ValueError("Ungültige Versionsnummer")
    return tuple(map(int, text.split(".")))


def local_version(path):
    match = re.search(r'^VERSION = "([0-9.]+)"$', path.read_text(), re.M)
    if not match:
        raise ValueError("Installierte Version nicht lesbar")
    version(match[1])
    return match[1]


def download(url):
    request = Request(url, headers={"User-Agent": "ApoDisplay-Updater"})
    with urlopen(request, timeout=30) as response:
        if not response.url.startswith("https://"):
            raise ValueError("Unsicheres Downloadziel")
        data = response.read(LIMIT + 1)
    if not 0 < len(data) <= LIMIT:
        raise ValueError("Unzulässige Downloadgröße")
    return data


def update(check):
    current = local_version(INSTALLED)
    print("Installiert:", current, flush=True)
    try:
        release = json.loads(download(API))
    except HTTPError as exc:
        if exc.code != 404:
            raise
        print("Kein öffentliches stabiles Release gefunden. Installation unverändert.")
        return
    tag = release["tag_name"]
    if release["draft"] or release["prerelease"] or not tag.startswith("v"):
        raise ValueError("Keine stabile Version")
    if version(tag[1:]) <= version(current):
        print("Kein neueres Release verfügbar.")
        return
    url = f"https://github.com/{REPO}/releases/download/{tag}/install.sh"
    assets = [a for a in release["assets"] if a["name"] == "install.sh"]
    if len(assets) != 1 or assets[0]["browser_download_url"] != url:
        raise ValueError("Installationspaket fehlt oder Downloadziel stimmt nicht")
    digest = assets[0].get("digest") or ""
    if not re.fullmatch("sha256:[0-9a-f]{64}", digest):
        raise ValueError("SHA-256-Prüfsumme fehlt")
    print("Verfügbar:", tag, flush=True)
    if check:
        return
    if os.geteuid():
        raise PermissionError("Bitte sudo apodisplay update verwenden")
    payload = download(url)
    if "sha256:" + hashlib.sha256(payload).hexdigest() != digest:
        raise ValueError("Prüfsumme stimmt nicht. Update abgebrochen.")
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "install.sh"
        script.write_bytes(payload)
        subprocess.run(["/bin/bash", str(script), "--expected", tag[1:]], check=True)


if __name__ == "__main__":
    try:
        if sys.argv[1] == "version":
            print("ApoDisplay", local_version(INSTALLED))
        elif sys.argv[1] in ("check-update", "update"):
            update(sys.argv[1] == "check-update")
        else:
            sys.exit(2)
    except (OSError, URLError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        sys.exit(f"Update nicht möglich. {exc}")
