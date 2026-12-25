"""Build the single, self-contained install.sh release asset from a fixed file list."""
import base64
import hashlib
import io
from pathlib import Path
import tarfile


ROOT = Path(__file__).resolve().parent.parent
FILES = """
LICENSE install.sh angebote.py folien.py app.py auth.py backup.py config.py media.py operations.py playlist.py storage.py
deploy/apodisplay-update.socket deploy/apodisplay-update@.service
deploy/install.sh deploy/setup.py deploy/update.py deploy/kiosk.py deploy/apodisplay
deploy/apodisplay-control.socket deploy/apodisplay-control@.service
deploy/apodisplay-offers.path deploy/apodisplay-offers.timer deploy/apodisplay-offers.service
deploy/apodisplay.service deploy/apodisplay-kiosk.service
static/offers.svg static/admin.js static/display.js static/library.js static/operations.js static/session.js static/style.css
templates/angebote.html templates/angebot-folie.html templates/admin.html templates/display.html templates/library.html templates/operations.html templates/playlist.html
""".split()


def build():
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as archive:
        for name in FILES:
            data = (ROOT / name).read_bytes()
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    import gzip
    payload = gzip.compress(buf.getvalue(), mtime=0)
    digest = hashlib.sha256(payload).hexdigest()
    encoded = base64.encodebytes(payload).decode()
    return f"""#!/bin/bash
# ApoDisplay release. The last line starts installation only after a complete download.
set -euo pipefail
install_apodisplay() {{
    local elevate=()
    if (( EUID != 0 )); then
        command -v sudo >/dev/null || {{ echo 'Bitte sudo installieren oder als root starten.' >&2; return 1; }}
        elevate=(sudo --)
    fi
    "${{elevate[@]}}" /bin/bash -s -- "$@" <<'APODISPLAY_INSTALL'
    set -euo pipefail
    umask 077
    tmp=$(mktemp -d)
    trap 'rm -rf -- "$tmp"' EXIT
    cd "$tmp"
    base64 -d > package.tgz <<'APODISPLAY_DATA'
{encoded}APODISPLAY_DATA
    echo '{digest}  package.tgz' | sha256sum --check
    tar -xzf package.tgz
    umask 022
    bash ./install.sh "$@" </dev/null
APODISPLAY_INSTALL
}}
install_apodisplay "$@"
"""


if __name__ == "__main__":
    dest = ROOT / "dist" / "install.sh"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(build())
    print(hashlib.sha256(dest.read_bytes()).hexdigest(), dest)
