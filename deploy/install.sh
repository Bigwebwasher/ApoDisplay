#!/usr/bin/env bash
# Native installation. Run as root from a reviewed checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $EUID -eq 0 ]] || { echo 'Bitte mit sudo starten.' >&2; exit 1; }
target=/opt/apodisplay/app
data=/var/lib/apodisplay
kiosk=false
if [[ ${1:-} == --kiosk ]]; then kiosk=true; shift; fi
legacy=${1:-}
if [[ -n "$legacy" ]]; then
    [[ -d "$legacy" && -f "$legacy/password" && -f "$legacy/display.db" && ! -e "$data" ]] ||
        { echo 'Migration erfordert ein vorhandenes Datenverzeichnis und ein freies Ziel.' >&2; exit 1; }
    [[ "$(stat -c %d "$legacy")" == "$(stat -c %d /var/lib)" ]] ||
        { echo 'Bitte zuvor einen Umzug über Dateisystemgrenzen vorbereiten.' >&2; exit 1; }
fi
service_user() {
    if ! id "$1" >/dev/null 2>&1; then
        useradd --system --user-group --home-dir "$2" --shell /usr/sbin/nologin "$1"
    fi
    [[ $(getent passwd "$1" | cut -d: -f6-) == "$2:/usr/sbin/nologin" ]] ||
        { echo "Dienstkonto $1 ist bereits anderweitig belegt." >&2; exit 1; }
}
service_user apodisplay-web "$data"
units=(deploy/apodisplay.service)
if $kiosk; then
    first_kiosk=true
    if [[ -f /etc/systemd/system/apodisplay-kiosk.service ]]; then first_kiosk=false; fi
    service_user apodisplay-kiosk /run/apodisplay-kiosk
    command -v cage >/dev/null
    python3 -c 'import gi; gi.require_version("WebKit", "6.0"); from gi.repository import WebKit'
    units+=(deploy/apodisplay-kiosk.service)
fi
python3 -c 'import flask, psutil, PIL, sqlite3'
for binary in gunicorn ffmpeg ffprobe pdftoppm pdfinfo; do command -v "$binary" >/dev/null; done
# Keep dependency checks and the verifier's exit status (pipefail).
# Ignore only the obsolete CPUAccounting setting shipped by xfsprogs.
LC_ALL=C systemd-analyze --no-pager verify "${units[@]}" 2>&1 |
    sed -E '\@^/usr/lib/systemd/system/(xfs_scrub_all\.service|system-xfs_scrub\.slice):[0-9]+: Support for option CPUAccounting= has been removed and it is ignored$@d' >&2
# Copy code before stopping the previous service.
install -d -o root -g root -m 0755 /opt/apodisplay
staging=$(mktemp -d /opt/apodisplay/release.XXXXXXXX)
chmod 755 "$staging"
install -d -m 0755 "$staging"/{static,templates}
install -m 0644 app.py auth.py backup.py config.py media.py operations.py playlist.py storage.py "$staging/"
install -m 0644 static/*.js static/*.css "$staging/static/"
install -m 0644 templates/*.html "$staging/templates/"
if systemctl is-active --quiet apodisplay; then systemctl stop apodisplay; fi
if [[ -n "$legacy" ]]; then
    mv -T "$legacy" "$data"
fi
if [[ -d "$data" && ! -L "$data" && $(stat -c %U "$data") != apodisplay-web ]]; then
    chown -Rh apodisplay-web:apodisplay-web "$data"
fi
install -d -m 0700 -o apodisplay-web -g apodisplay-web "$data"
if [[ -d "$target" ]]; then
    mv "$target" "$staging.previous"
fi
mv "$staging" "$target"
if [[ ! -e "$data/password" ]]; then
    echo 'Erstes Verwaltungspasswort (bitte sicher aufbewahren)'
    (cd "$target" && runuser -u apodisplay-web -- env APO_DATA="$data" python3 -m flask --app app init)
fi
install -D -m 0755 deploy/apodisplay /usr/local/bin/apodisplay
install -m 0644 deploy/update.py /opt/apodisplay/
install -m 0644 deploy/apodisplay.service deploy/apodisplay-update.socket deploy/apodisplay-update@.service /etc/systemd/system/
if $kiosk; then
    install -m 0644 deploy/apodisplay-control.socket deploy/apodisplay-control@.service /etc/systemd/system/
    install -m 0644 deploy/kiosk.py /opt/apodisplay/
    install -m 0644 deploy/apodisplay-kiosk.service /etc/systemd/system/
fi
systemctl daemon-reload
systemctl --quiet enable --now apodisplay-update.socket
systemctl start apodisplay
systemctl --quiet is-active apodisplay || { echo 'Webdienst ist nicht aktiv.' >&2; exit 1; }
if $kiosk; then
    systemctl --quiet enable --now apodisplay-control.socket
    if $first_kiosk; then
        systemctl --quiet enable apodisplay apodisplay-kiosk
        systemctl start apodisplay-kiosk
    else
        systemctl try-restart apodisplay-kiosk
    fi
fi
