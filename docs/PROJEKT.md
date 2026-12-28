# ApoDisplay – Handbuch

[Kurzanleitung](../README.md) · [Entwicklungsgrundsätze](#entwicklungsgrundsätze) · [Tastenkürzel](#tastenkürzel) · [Terminalbefehle](#terminalbefehle) · [Diagnose](#dienste-und-diagnose) · [Installation](#neuinstallation-und-update) · [Bedienung](#bedienung) · [Monatsangebote (Alpha)](MONATSANGEBOTE.md) · [Wartung](#betrieb-und-wartung)

## Start und Installation

Die lokale IPv4-Adresse mit `hostname -I` ermitteln und im Browser
anstelle von `SERVER-IP` einsetzen.

- Verwaltung unter `http://SERVER-IP:8080/`
- Anzeige unter `http://SERVER-IP:8080/display`
- Der Kiosk verwendet lokal `http://127.0.0.1:8080/display`.

### Lokale Anzeige steuern

Unter **Bildschirm → Lokale Anzeige** lässt sich der Kiosk am angeschlossenen
Bildschirm starten, stoppen und neu starten. Die Seite zeigt den Zustand und
die Autostart-Einstellung an. Die gleichen Aktionen stehen per SSH oder an
der Konsole zur Verfügung. Änderungen benötigen sudo, der Status ist frei lesbar.

### Tastenkürzel

Die ersten beiden Kombinationen gelten an der Tastatur des Mini-PCs. Sie wechseln die Konsole, während der Kiosk weiterläuft. Die übrigen Tasten gelten in der Webverwaltung.

| Bereich | Taste | Funktion |
| --- | --- | --- |
| Mini-PC | **Strg + Alt + F1** | Zum Terminal auf tty1 wechseln |
| Mini-PC | **Strg + Alt + F7** | Zur laufenden Anzeige auf tty7 zurückkehren |
| Angebotsvorschau | **←** / **→** | Vorheriges oder nächstes Angebot anzeigen |
| Angebotsvorschau oder Mediathek | **Esc** | Vorschaufenster schließen |
| Wiedergabeliste | **Esc** | Ziehen eines Eintrags abbrechen |
| Wiedergabeliste | **Enter** | Eine gültige Eingabe im Sekundenfeld übernehmen |

### Terminalbefehle

Die Befehle funktionieren direkt am Mini-PC oder per SSH. Für Änderungen
an der Anzeige fragt ApoDisplay bei Bedarf nach dem sudo-Passwort.
Die Kioskbefehle setzen eine Installation mit Bildschirmausgabe voraus.

| Befehl | Wirkung |
| --- | --- |
| `apodisplay status` | Zustand von Anzeige, Autostart und Webdienst sowie aktive Konsole anzeigen |
| `apodisplay stop` | Anzeige beenden und zum Terminal auf tty1 wechseln |
| `apodisplay start` | Anzeige starten und auf tty7 einblenden |
| `apodisplay restart` | Anzeige neu starten |
| `apodisplay autostart off` | Automatischen Start der Anzeige beim Hochfahren ausschalten |
| `apodisplay autostart on` | Automatischen Start der Anzeige beim Hochfahren einschalten |
| `apodisplay version` | Installierte Version anzeigen |
| `apodisplay check-update` | Auf GitHub nach einer neueren stabilen Version suchen |
| `apodisplay update` | Verfügbares Update herunterladen, prüfen und installieren |

**Nur bis zum Neustart deaktivieren** · Bei aktivem Autostart genügt
`apodisplay stop`. Die Webverwaltung bleibt erreichbar. Auf tty1 wird
auch eine offene Terminalsitzung sichtbar. Für eine dunkle Anzeige im
öffentlichen Bereich stattdessen **Bildschirm → Schwarzbild** wählen.

**Anzeige sofort und dauerhaft deaktivieren**

```sh
apodisplay autostart off
apodisplay stop
```

**Anzeige und Autostart wieder einschalten**

```sh
apodisplay autostart on
apodisplay start
```

Die Autostart-Einstellung allein ändert die laufende Wiedergabe nicht.
[Auch den Webdienst abschalten, Dienste prüfen und Protokolle lesen](#dienste-und-diagnose).

### Dienste und Diagnose

**Nur die Webverwaltung neu starten**

```sh
sudo systemctl restart apodisplay
```

**Anzeige und Webverwaltung bis zum Neustart anhalten**

```sh
apodisplay stop
sudo systemctl stop apodisplay
```

**ApoDisplay vollständig abschalten und den Autostart deaktivieren**

Vorher eine laufende Aktualisierung abschließen lassen. Danach ist die
Webverwaltung nicht erreichbar. Zum Wiedereinschalten die lokale Konsole
oder SSH verwenden.

```sh
sudo systemctl disable --now apodisplay-offers.path apodisplay-offers.timer apodisplay-update.socket apodisplay-control.socket apodisplay-kiosk apodisplay
sudo systemctl stop apodisplay-offers.service
sudo chvt 1
```

**Alle Dienste einschließlich Autostart wieder einschalten**

```sh
sudo systemctl enable --now apodisplay-offers.path apodisplay-offers.timer apodisplay-update.socket apodisplay-control.socket apodisplay apodisplay-kiosk
```

**Installation ohne Kiosk** · Beim vollständigen Abschalten und Einschalten
die ersten beiden Befehle verwenden. Der dritte schaltet wieder ein.

```sh
sudo systemctl disable --now apodisplay-offers.path apodisplay-offers.timer apodisplay-update.socket apodisplay
sudo systemctl stop apodisplay-offers.service
sudo systemctl enable --now apodisplay-offers.path apodisplay-offers.timer apodisplay-update.socket apodisplay
```

**Konsole wechseln, ohne den Kiosk zu beenden** · Mit Strg+Alt+F1 zum
Terminal und mit Strg+Alt+F7 zurück. Per SSH sind `sudo chvt 1` und
`sudo chvt 7` die entsprechenden Befehle.

| Diagnose | Befehl |
| --- | --- |
| IP-Adressen des Mini-PCs | `hostname -I` |
| Freier Platz für Daten und Updatesicherungen | `df -h /var/lib/apodisplay /var/backups` |
| Status der Dienste | `systemctl status apodisplay apodisplay-kiosk apodisplay-control.socket apodisplay-update.socket --no-pager` |
| Automatischer Abruf | `systemctl status apodisplay-offers.timer apodisplay-offers.path --no-pager` |
| Letzte Angebotsabrufe | `sudo journalctl -u apodisplay-offers.service -n 30` |
| Webdienst seit dem letzten Start | `sudo journalctl -b -u apodisplay` |
| Kiosk seit dem letzten Start | `sudo journalctl -b -u apodisplay-kiosk` |
| Grafikausgabe und Browser | `sudo journalctl -b _UID="$(id -u apodisplay-kiosk)"` |
| Befehle der Kiosksteuerung | `sudo journalctl -b -u 'apodisplay-control@*.service'` |
| Updateaufträge der Webverwaltung | `sudo journalctl -b -u 'apodisplay-update@*.service'` |


### Neuinstallation und Update

Auf einem dedizierten Mini-PC mit Ubuntu Server 26.04 LTS (amd64 oder
arm64) das geprüfte Paket `install.sh` ausführen. Es fordert bei
Bedarf über sudo Administratorrechte an. Dazu das Ubuntu-Passwort eingeben.
Derselbe Befehl funktioniert im Quellverzeichnis. Benötigt werden Bash, Python 3, systemd,
die Ubuntu-Paketquellen einschließlich Universe und für den Kiosk ein
Grafikausgang mit freier Konsole tty7.

```sh
bash install.sh
```

Der Installer prüft das System, installiert fehlende Pakete und startet
Webdienst und Kiosk. Er zeigt das automatisch erzeugte Passwort einmalig an.
Es gehört nicht in eine öffentlich lesbare Logdatei. Ohne Bildschirm bei
der Erstinstallation `bash install.sh --web-only` verwenden. Der
Webdienst startet in beiden Fällen beim Hochfahren. Ein Update behält die
Installationsart bei.

### Initialpasswort

Das Passwort für die Webverwaltung steht bei der Erstinstallation im
Terminal direkt unter **Erstes Verwaltungspasswort (bitte sicher aufbewahren)**.
Bei einer SSH-Installation im selben SSH-Fenster nach oben scrollen.
An der ersten lokalen Konsole mit Strg+Alt+F1 zur Installationsausgabe
und mit Strg+Alt+F7 zurück zum Kiosk wechseln.

**Falls die Installationsausgabe gespeichert wurde** · Der Installer legt
selbst keine Protokolldatei mit dem Passwort an. Wurde die Ausgabe ausdrücklich
nach `/root/apodisplay-install.log` umgeleitet, zeigt dieser Befehl die
ursprüngliche Passwortzeile an. Nur an einem geschützten Terminal ausführen.

```sh
sudo grep -A1 '^Erstes Verwaltungspasswort' /root/apodisplay-install.log
```

Nach einer Passwortänderung gilt das ursprüngliche Passwort nicht mehr.
Ein Update behält das aktuelle Passwort bei. ApoDisplay speichert unter
`/var/lib/apodisplay/password` nur einen Hash. Daraus lässt sich das
Passwort nicht auslesen.

**Wenn das Passwort verloren ist** · Mit sudo-Rechten lässt sich ein
neues zufälliges Verwaltungspasswort setzen. Der folgende Befehl ersetzt
das bisherige Passwort, meldet alle Websitzungen ab und zeigt das neue
Passwort einmalig an. Medien und Wiedergabeliste bleiben erhalten.

```sh
sudo -u apodisplay-web /usr/bin/python3 -I - <<'PY'
import os
import secrets
from pathlib import Path
from tempfile import NamedTemporaryFile
from werkzeug.security import generate_password_hash

target = Path("/var/lib/apodisplay/password")
password = secrets.token_urlsafe(15)
with NamedTemporaryFile(mode="w", dir=target.parent, delete=False) as tmp:
    tmp.write(generate_password_hash(password, method="scrypt"))
os.replace(tmp.name, target)
print("Neues Verwaltungspasswort:", password)
PY
```

### Kiosk auf einem dedizierten Server

Cage startet auf tty7 als apodisplay-kiosk eine eigene Wayland-Sitzung.
Vor dem Start erzeugt der Dienst unter `/run/apodisplay-kiosk/icons`
einen transparenten Mauszeiger für Cage. GTK und die Anzeigeseite
blenden den Zeiger ebenfalls aus. Zwei Sekunden nach dem Öffnen des
Fensters bewegt `wlrctl pointer move 10000 10000` den Zeiger zusätzlich
einmalig nach rechts unten. Bei einem Fehler läuft die Anzeige weiter.
Die Einstellung gilt nur im Kiosk. Für ein Offline-Update mit lokaler
Anzeige muss das Ubuntu-Paket `wlrctl` vorab installiert sein.
Der Kioskdienst deaktiviert in dieser Sitzung die Anbindung an den
Barrierefreiheitsbus AT-SPI mit `GTK_A11Y=none` und einer leeren
`WEBKIT_A11Y_BUS_ADDRESS`. Das betrifft nur die lokale Vollbildanzeige.
Die Webverwaltung im Browser bleibt unverändert zugänglich.
WebKitGTK lädt die lokale Anzeige. Für VMware mit vmwgfx richtet die
Erstinstallation Software-Rendering in /etc/apodisplay-kiosk.conf ein.
Eine vorhandene Konfiguration bleibt erhalten. Bei Bedarf die folgenden
Werte für Software-Rendering verwenden und den Kiosk neu starten.

```ini
WLR_RENDERER=pixman
GSK_RENDERER=cairo
WEBKIT_DISABLE_DMABUF_RENDERER=1
```

### Software-Update in der Webverwaltung

Unter **System → Software-Update** zeigt ApoDisplay die installierte Version,
die zuletzt gefundene Version und den Zeitpunkt der letzten erfolgreichen
Prüfung. **Nach Updates suchen** ruft das aktuelle stabile GitHub-Release ab.
Der grüne Punkt neben „System“ weist auf ein verfügbares Update hin.
Unter „Was ist neu?“ stehen die Release-Hinweise.

Vor der Aktualisierung eine Sicherung herunterladen. Mit **Update installieren**
und einer Bestätigung wird die angezeigte Version angefordert. Ändert sich
das angebotene Paket, ist eine neue Bestätigung erforderlich. Der Auftrag
läuft unabhängig vom Browser weiter. Während des Dienstneustarts sind
Anzeige und Verwaltung kurz unterbrochen. Die Seite stellt die Verbindung
selbst wieder her. Nach Ablauf der Sitzung erneut anmelden.

Der Webdienst nimmt nur authentifizierte Anfragen mit Sitzungstoken an.
Der separate systemd-Dienst akzeptiert über einen lokalen Socket nur die
Prüfung und das bestätigte Update. Die Webverwaltung hat keine sudo-Rechte.
Die letzte Webprüfung wird in /var/lib/apodisplay-updates/status.json gespeichert.
Die Versionsabfrage im Terminal ist unabhängig davon.

### Version und Aktualisierung im Terminal

```sh
apodisplay version
apodisplay check-update
apodisplay update
```

**Bei installierter Version 0.8.0 oder 0.8.1** noch einmal
`sudo apodisplay update` verwenden. Ab 0.8.2 fordert ApoDisplay die
Administratorrechte für die Installation selbst an. Bei Bedarf fragt
sudo nach dem Ubuntu-Passwort. Versionsabfrage und Updateprüfung
benötigen keine Administratorrechte.

Nur die beiden letzten Befehle kontaktieren GitHub. Die Prüfung informiert
über eine neuere stabile Version. Das Update lädt das zugehörige install.sh
und vergleicht den SHA-256-Wert mit der GitHub-Release-API. Fehlende
Prüfsummen, unpassende Versionen und Vorabversionen werden abgewiesen.
Die Prüfsumme schützt vor Übertragungsfehlern. Sie ist keine unabhängige
Signatur des Herausgebers. Die Vertrauensbasis ist das GitHub-Repository.

Fehlt der Updatebefehl, einmal das neue Installationspaket ausführen. Während des Updates
sind Webverwaltung und Anzeige kurzzeitig unterbrochen.

**USB und Offlinebetrieb** · Die erzeugte Datei `dist/install.sh` enthält
die Anwendung und die Installationsskripte. Für eine Installation ohne
Netz auf dem Ziel die Ubuntu-Pakete vorab bereitstellen und installieren.
Das Skript listet fehlende Pakete auf und bricht im Offline-Modus vor dem
Dienststopp ab. Das Betriebssystem und seine Pakete sind im Paket nicht enthalten.

```sh
bash /pfad/zum/usb-stick/install.sh --offline
```

### Updatesicherung

Bei Updates legt der Installer im gestoppten Zustand eine vollständige
Kopie der Programmdateien, Dienstdefinitionen und Anwendungsdaten unter
`/var/backups/apodisplay/update-…/` an. Die Verzeichnisstruktur entspricht
den ursprünglichen Pfaden. Die Kopie enthält Passwort-Hash, Sitzungsschlüssel
und vorhandene ZIP-Sicherungen. Nur für Administratoren zugänglich halten.
Vorab freien Platz für eine weitere vollständige Kopie einplanen. Erst
nach erfolgreicher Prüfung markiert der Installer ab 0.8.4 die Sicherung
mit `.apodisplay-success` und behält die zwei neuesten markierten Kopien.
Unmarkierte Sicherungen, fehlgeschlagene Versuche und bereits vorhandene
`release.*.previous`-Verzeichnisse in `/opt/apodisplay` bei Bedarf manuell
prüfen. Die automatisierte Bereinigung lässt sie und die ZIP-Sicherungen
in der Webverwaltung unangetastet. Eine externe Sicherung bleibt sinnvoll.

Schlägt der Programmwechsel oder der anschließende Funktionstest fehl,
stellt das Skript die vorherigen Dateien und Dienste automatisch wieder her.
Die Sicherung wird dabei zurückverschoben. Der fehlerhafte Stand liegt im
Unterordner failed. Paketinstallationen von Ubuntu werden nicht zurückgesetzt.
Ein Stromausfall während des Updates kann eine manuelle Reparatur erfordern.
Direkte Aufrufe von deploy/install.sh umgehen diese Prüfungen und sind nur
für die interne Installation vorgesehen.

### Entwicklungsgrundsätze

**Keep it simple. Always!** Im Zweifel gilt die einfachere Lösung.

- So wenig Code wie möglich, so viel wie nötig. Bewährte Lösungen beibehalten.
- Nur optimieren, wenn sich ein konkreter praktischer Vorteil benennen lässt. Zuverlässigkeit und Wartbarkeit haben Vorrang vor kleinen Ressourceneinsparungen.
- Zusätzliche Abhängigkeiten nur einführen, wenn sie für die Aufgabe erforderlich sind. Keine vorsorglichen Erweiterungen für hypothetische Anforderungen.
- Wenige verständliche Wiederholungen sind besser als eine komplizierte Abstraktion. Gemeinsam geltende Grenzwerte und Auswahlmöglichkeiten an einer Stelle pflegen.
- Einstellungen auf tatsächlich benötigte Entscheidungen beschränken. Für überschaubare Datenmengen einfache Abläufe bevorzugen, etwa den vollständigen Angebotsabruf.
- Änderungen mit den vorhandenen Tests absichern und die betroffene Dokumentation im selben Schritt aktualisieren.

### Release vorbereiten

Bei Änderungen an Import, Zeitsteuerung, Wiedergabe oder Sicherung der Monatsangebote im selben Commit [MONATSANGEBOTE.md](MONATSANGEBOTE.md) und die betroffenen Tests aktualisieren. Vor jeder Veröffentlichung die beschriebenen Fristen und Fehlerfälle mit `angebote.py`, den systemd-Diensten, `playlist.py`, `static/display.js`, `backup.py` und `tests/test_offers.py` abgleichen. Den Alpha-Status in README, Handbuch, Änderungsprotokoll und Release-Hinweisen prüfen.

```sh
python3 -m unittest -q
python3 deploy/build.py
bash -n dist/install.sh
(cd dist && sha256sum install.sh > SHA256SUMS && sha256sum -c SHA256SUMS)
```

Das Buildskript verpackt eine feste Liste von Programmdateien und gibt
die SHA-256-Prüfsumme der fertigen Datei aus. Für ein stabiles Release
müssen die Versionsnummer in config.py und der Tag (z. B. v0.9.1) übereinstimmen.
Die erzeugte Datei dist/install.sh als Release-Datei mit dem Namen install.sh
zusammen mit `SHA256SUMS` hochladen. Das gleichnamige Startskript im Projektstamm benötigt den ganzen
Quellordner und eignet sich nicht als einzelne Release-Datei.

Der folgende Befehl für die Online-Erstinstallation führt das veröffentlichte Skript
mit Administratorrechten aus. Nur bei Vertrauen in die Quelle verwenden.

```sh
curl -fsSL https://github.com/Bigwebwasher/ApoDisplay/releases/latest/download/install.sh | bash
```

### Pfade und Netzwerk

- /opt/apodisplay/app enthält den Programmcode. Der Webdienst läuft als eigener
  Benutzer apodisplay-web ohne Login und ohne Schreibzugriff auf den Code.
- /var/lib/apodisplay enthält Datenbank, Medien, Vorschaubilder, Protokolle,
  Sitzungsgeheimnis und Passwort-Hash.
- /etc/systemd/system/apodisplay.service startet Gunicorn mit einem Worker und
  vier Threads auf HTTP-Port 8080. Die Anzeige und die aktiven Wiedergabedateien
  sind im lokalen Netz ohne Anmeldung erreichbar.
- HTTP überträgt auch das Passwort und das Sitzungscookie unverschlüsselt.
  Die Verwaltung nur in einem vertrauenswürdigen Netz verwenden.

Die Wiedergabe und die Verwaltung funktionieren offline. Für Online-Updates
benötigt der Updatedienst Zugang zu GitHub und bei fehlenden Paketen zu den
Ubuntu-Paketquellen. Die Suche nach Software-Updates erfolgt nur auf Anforderung.

## Monatsangebote

**Alpha.** [Einrichtung, Zeitplan, Ausfälle, Löschen und Wiederherstellung](MONATSANGEBOTE.md) sind separat dokumentiert. Vor dem Einsatz die angezeigten Preise und die Verfügbarkeit mit der Apotheke abgleichen.

## Bedienung

![Wiedergabeliste mit deaktivierten Monatsangeboten, Anzeigedauer und Bildschirmvorschau](screenshots/wiedergabeliste.png)

1. Im Browser `http://SERVER-IP:8080/` öffnen und anmelden.
2. „Mediathek“ öffnen, „Datei auswählen“ und „Hochladen“ anklicken.
   Alternativ eine Datei in den gestrichelten Bereich ziehen, um sie sofort hochzuladen. Pro Import ist eine Datei bis 256 MiB möglich. Die Seite geöffnet lassen,
   bis die Verarbeitung abgeschlossen ist. Videos können mehrere Minuten dauern.
3. Über Suche und Dateitypfilter ein Medium finden. Auf das Vorschaubild
   klicken, um PDF-Seiten durchzublättern, ein Video abzuspielen oder ein
   Bild zu prüfen. „＋ Zur Liste“ fügt es einmalig und ausgeblendet hinzu.
4. Über „In der Liste“ zum Eintrag springen. Den Schalter auf „An“ stellen.
   Zum Sortieren den gepunkteten Griff ziehen und an der grünen Linie loslassen.
   Mit der Maus lässt sich auch das Vorschaubild ziehen. Escape bricht ab.
   Alternativ die Pfeile verwenden. Die Sekundenangabe öffnet das Eingabefeld
   für die Dauer von Bildern bzw. je PDF-Seite (1 bis 3600 Sekunden).
   Videos laufen stumm in voller Länge.
5. Die Vorschau läuft unabhängig vom Apothekenbildschirm. „Anzeige öffnen“
   zeigt die öffentliche Endlosschleife. Diese prüft etwa jede Sekunde die Version. Bei unverändertem Stand
   erfolgt keine erneute Übertragung der Liste. Der Kiosk zeigt die Seite automatisch im Vollbild.
6. Dauer, Reihenfolge und Sichtbarkeit werden automatisch gespeichert.
   „Rückgängig“ gilt für diese Schritte bis zum Verlassen oder Neuladen
   der Seite. Bei gleichzeitigen Änderungen den aktuellen Stand neu laden.
7. „Aus Liste entfernen“ behält das Medium in der Mediathek.
   „Löschen“ in der Mediathek entfernt nach Bestätigung auch aktive Einträge,
   alle PDF-Seiten, Videodateien und Vorschaubilder vom Server. Bereits
   angelegte Sicherungen bleiben erhalten. Bei der Wiederherstellung einer
   Sicherung, die das Medium enthält, erscheint es erneut in der Mediathek.
   Auch externe Kopien bleiben unberührt.

## Unterstützte Medien

- JPG, PNG und WebP bis 24 Megapixel, optimiert auf höchstens 3840 Pixel
  Kantenlänge. Transparenz wird weiß.
- Ungeschützte PDFs bis 50 Seiten. Poppler erzeugt pro Seite ein JPEG mit
  2560 Pixeln langer Kante. Die Seiten bleiben als ein Listeneintrag zusammen.
- MP4, MOV, M4V und WebM bis 10 Minuten mit von FFmpeg lesbarer Videospur.
  FFmpeg erzeugt eine stumme H.264-MP4-Datei bis 1920 × 1080 und ein
  Vorschaubild. Der Browser muss H.264 abspielen können. Die Konvertierung
  bricht nach zehn Minuten Rechenzeit ab.
- Die Mediathek speichert die Wiedergabefassungen. Originale separat aufbewahren.

## Bildschirm und System

![Bildschirmsteuerung mit Pause, Schwarzbild, Übergang, Logo und Kioskstart](screenshots/bildschirm.png)

- „Bildschirm“ steuert alle geöffneten Anzeigen. Die Vorschau der Liste bleibt unabhängig.
  Pause hält die Position. Schwarzbild blendet auch das Logo aus und hält
  die Wiedergabe bis zur Aufhebung an. Eine vorherige Pause bleibt gesetzt.
  Die Steuerzustände überstehen einen Neustart, die Abspielposition nicht.
- Der Übergang gilt für alle Medien. Standard ist Überblenden (450 ms).
  Ein eigenes Logo hochladen, Ecke und Breite auswählen und speichern.
- Der Status zeigt Rückmeldungen der Browser pro IP-Adresse an. Nach acht
  Sekunden ohne Meldung gilt die Anzeige als getrennt. Das ist keine Prüfung
  der HDMI-Verbindung. Die Systemseite zeigt Linux-Messwerte und das
  Anwendungsprotokoll. Weitere Dienstfehler über `journalctl -u apodisplay`.
- Passwortwechsel unter „System“ mit bisherigem Passwort und zweimaliger
  Eingabe des neuen Passworts (10 bis 256 Zeichen). Gespeichert wird ein
  gesalzener scrypt-Hash in /var/lib/apodisplay/password. Alle Sitzungen werden ungültig.
  Nach 30 Minuten Inaktivität läuft eine Sitzung ab. Pro IP-Adresse sind
  fünf fehlgeschlagene Anmeldungen in 60 Sekunden zulässig.
- Sicherungen liegen in /var/lib/apodisplay/backups. Zur Wiederherstellung eine lokale
  Sicherung auf der Systemseite wählen. Die Anwendung sichert vorher den
  aktuellen Stand. Fehlen darin Dateien, werden unvollständige Medien in
  dieser zusätzlichen Sicherung ausgelassen. Passwort und Sitzungen sind keine Archivbestandteile.
  Für einen Rechnerwechsel die eigene unveränderte ZIP-Datei mit ihrem ursprünglichen
  Dateinamen auf den Zielrechner übertragen. Im Ordner mit der Datei
  `sudo install -o apodisplay-web -g apodisplay-web -m 600 DATEINAME.zip /var/lib/apodisplay/backups/`
  ausführen. Dabei einen bereits vorhandenen Dateinamen nicht überschreiben. Nur vertrauenswürdige Archive verwenden.
  Alte Sicherungen bei Bedarf löschen. Der verfügbare Speicher muss für
  die Sicherung und für eine entpackte Kopie ausreichen.
- „Protokolle löschen“ leert nach Bestätigung das aktuelle Fehlerprotokoll
  und entfernt beide älteren Protokolldateien, sofern vorhanden. Neue Fehler
  werden weiterhin erfasst. Das systemd-Journal bleibt unverändert.

## Betrieb und Wartung

- Die Anwendung erzeugt Vorschaubilder bis 480 × 270 Pixel, lädt das nächste
  Medium vor und prüft zwischengespeicherte Daten vor erneuter Verwendung.
  Sie überspringt defekte Medien vorübergehend. Bei einem blockierten Video
  ohne Zeitfortschritt greift nach rund sechs Sekunden die Wiederanlaufprüfung.
  Der Kiosk-Wächter erwartet innerhalb von 30 Sekunden die erste Rückmeldung
  der Anzeige, danach höchstens 20 Sekunden Abstand. Pause, Schwarzbild und
  fehlende Serververbindung unterbrechen die Rückmeldungen nicht. Bei einem
  Ausfall beendet der Wächter die eigene Prozessgruppe. systemd startet den
  Kiosk nach drei Sekunden neu. Ein eingefrorenes HDMI-Bild bei weiterhin
  funktionierendem JavaScript wird damit nicht erkannt.
- Beim Dienststart werden unterbrochene Löschungen geprüft, nicht mehr
  verwendete ApoDisplay-Mediendateien und Arbeitsverzeichnisse aufgeräumt
  und fehlende Vorschaubilder nacherstellt. Im Datenordner keine fremden
  Dateien unter internen Mediennamen ablegen.
- Vor Import und Sicherung prüft die Anwendung den Platz. Eine Reserve von
  256 MiB ist vorgesehen. Der Systemstatus warnt unter 1 GiB freiem Speicher.
- Standardmäßig bleiben Sicherungen erhalten. Optional in /etc/apodisplay.conf
  eine Zeile `APO_KEEP_BACKUPS=10` eintragen und den Dienst neu starten.
  Beim nächsten manuellen Sichern bleiben dann die zehn jüngsten automatisch
  benannten ZIP-Dateien erhalten. Der Wert 0 schaltet die Bereinigung aus.
- Beim Import gelten die Grenzen aus config.py. Die ZIP-Dateien sind
  unkomprimierte lokale Archive. Die Wiederherstellung prüft Dateinamen,
  Medienliste und Archivinhalt. Nur eigene vertrauenswürdige ZIPs verwenden.
  Dienstprotokoll mit `sudo journalctl -u apodisplay` prüfen.

## Tests

`python3 -m unittest -v` im Projektstamm führt die Tests mit temporären Daten aus.
`tests/test_offers.py` prüft Abruf, Monatswechsel, Ausfälle und Sicherungen.
`tests/test_install.py` und `tests/test_webupdate.py` prüfen Installation und Updates.
`tests/test_app.py` prüft die Kernfunktionen. `tests/test_release.py` deckt unter anderem
Löschfehler, Wiederherstellung mit fehlenden Dateien, gleichzeitige Bedienung
während der Sicherung, Sitzungen, Zwischenspeicherung und Speichergrenzen ab.
Zum Prüfen der Skripte mit installiertem Node.js im Projektverzeichnis:

```sh
for file in static/*.js; do node --check "$file" || exit 1; done
```
