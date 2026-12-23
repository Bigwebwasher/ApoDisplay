# ApoDisplay 0.7.1

## Start und Installation

ApoDisplay wurde unter Ubuntu Server 26.04.1 LTS auf ARM64 getestet.
Der Praxistest auf einem x86-64-Mini-PC steht noch aus.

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

| Befehl | Wirkung |
| --- | --- |
| `apodisplay status` | Anzeige, Autostart, Webdienst und aktive Konsole anzeigen |
| `apodisplay stop` | Kiosk beenden und zum Terminal auf tty1 wechseln |
| `apodisplay start` | Kiosk starten und auf tty7 anzeigen |
| `apodisplay restart` | Kiosk neu starten |
| `apodisplay autostart off` | Ab dem nächsten Hochfahren im Terminal bleiben |
| `apodisplay autostart on` | Ab dem nächsten Hochfahren den Kiosk starten |

Die Autostart-Befehle ändern die laufende Anzeige nicht. Der Webdienst bleibt
erreichbar. Beim Stoppen wird auch eine bereits angemeldete Sitzung auf tty1
sichtbar. Daher vor dem Einsatz vor Publikum dort abmelden. Für eine dunkle
Anzeige die Funktion „Schwarzbild“ verwenden.

Die Websteuerung sendet ausschließlich die festgelegten Aktionen über
/run/apodisplay-control.sock an den lokal aktivierten systemd-Dienst.
Das Webkonto erhält keine sudo-Rechte. Ohne Kioskinstallation entfällt
dieser Bereich. Beim ersten Installieren mit --kiosk wird der automatische
Start aktiviert. Updates erhalten den Autostart und eine gestoppte Anzeige.

Weitere Diagnose per SSH:

```sh
systemctl status apodisplay apodisplay-kiosk --no-pager
sudo systemctl restart apodisplay-kiosk
journalctl -b -u apodisplay-kiosk
journalctl -b _UID="$(id -u apodisplay-kiosk)"
```

Zum Abschalten des automatischen Starts und Anhalten beider Dienste:

```sh
sudo systemctl disable --now apodisplay-kiosk apodisplay
sudo chvt 1
```

Zum erneuten Einschalten:

```sh
sudo systemctl enable --now apodisplay apodisplay-kiosk
```

### Neuinstallation und Update

Auf einem frischen Ubuntu im Projektverzeichnis ausführen. Für die einmalige
Paketinstallation werden ein Paketarchiv oder vorbereitete Offlinepakete benötigt.

```sh
sudo apt-get install python3-flask python3-pil gunicorn poppler-utils ffmpeg python3-psutil
python3 -m unittest -v
sudo bash deploy/install.sh
```

Das Skript erzeugt bei der ersten Einrichtung ein Verwaltungspasswort und gibt
es einmal aus. Das Passwort sicher ablegen. Bei Updates zuerst das gesamte
Datenverzeichnis im gestoppten Zustand sichern. Erneut install.sh ausführen.
Ohne Option startet das Skript nur den Webdienst und ändert den Autostart
nicht. Bei einer reinen Webinstallation nach dem Booten bei Bedarf
`sudo systemctl start apodisplay` ausführen.
Das vorherige Programmverzeichnis bleibt bei Updates unter /opt/apodisplay
als release.*.previous liegen.

Für eine einmalige Migration von 0.5.1 vorab eine vollständige Sicherung
erstellen. Nur wenn /var/lib/apodisplay noch nicht existiert und auf demselben
Dateisystem liegt, den bisherigen absoluten Pfad als Argument übergeben.
Die Migration verschiebt die Daten, einschließlich Kennwort und Sitzungsdatei.

```sh
sudo bash deploy/install.sh /pfad/zur/bisherigen/instance
```

### Kiosk auf einem dedizierten Server

Für den Kiosk die folgenden Pakete zusätzlich zu den Webpaketen installieren.
Die Option `--kiosk` beim ersten Installieren und bei Updates verwenden.
Die Konsole tty7 muss frei sein. Die Installation schaltet direkt darauf um.
Zur Wartung SSH nutzen oder mit Strg+Alt+F1 zur Konsole wechseln und mit
Strg+Alt+F7 zurück. Keine angemeldete Administrationskonsole offen lassen.

```sh
sudo apt-get install --no-install-recommends cage python3-gi gir1.2-webkit-6.0 \
  gstreamer1.0-libav gstreamer1.0-plugins-good gstreamer1.0-plugins-base \
  gstreamer1.0-plugins-bad fonts-dejavu-core libgl1-mesa-dri kbd dbus-user-session
sudo bash deploy/install.sh --kiosk
```

Cage öffnet als Benutzer apodisplay-kiosk eine eigene Wayland-Sitzung ohne
Desktop. /opt/apodisplay/kiosk.py zeigt die lokale Seite mit WebKitGTK an.
Die Webanwendung und die Grafik laufen unter getrennten Dienstkonten.
Beim Update von 0.6.0 übernimmt apodisplay-web das Datenverzeichnis.

**Nur bei fehlender 3D-Unterstützung** wie in der VMware-Entwicklungs-VM
vor dem Kioskstart /etc/apodisplay-kiosk.conf mit diesen Zeilen anlegen.
Auf dem physischen Mini-PC zunächst ohne diese Datei testen.

```ini
WLR_RENDERER=pixman
GSK_RENDERER=cairo
WEBKIT_DISABLE_DMABUF_RENDERER=1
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

### Netzwerk und Offlinebetrieb prüfen

- Zugriff auf das Apothekennetz begrenzen und ausgehende Internetverbindungen
  des Mini-PCs sperren. Die bestehenden Netzwerkregeln dabei prüfen.
- Offlinebetrieb überprüfen. Bibliotheken und Schriften ausschließlich lokal
  laden, keine Cloud-Dienste oder Telemetrie verwenden.
- Passwort-Hashing und die Begrenzung der Anmeldeversuche beibehalten und testen.

## Bedienung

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
   angelegte Sicherungen bleiben erhalten. Sie können das Medium bei einer
   Wiederherstellung wieder hinzufügen. Auch externe Kopien bleiben unberührt.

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
  Beim ersten Start nach dem Update werden bisherige Bilder automatisch
  übernommen. Bereits offene Anzeigefenster einmal neu laden.

## Bildschirm und System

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
  Für einen Rechnerwechsel die eigenen unveränderten ZIPs als Dienstbenutzer
  ins Sicherungsverzeichnis kopieren. Nur vertrauenswürdige Archive verwenden.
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

`python3 -m unittest -v` führt 28 Tests mit temporären Daten aus.
test_app.py prüft die Kernfunktionen. test_release.py deckt unter anderem
Löschfehler, Wiederherstellung mit fehlenden Dateien, gleichzeitige Bedienung
während der Sicherung, Sitzungen, Zwischenspeicherung und Speichergrenzen ab.
Zum Prüfen der Skripte mit installiertem Node.js im Projektverzeichnis:

```sh
for file in static/*.js; do node --check "$file" || exit 1; done
```

Auf der ARM64-VM mit Ubuntu Server 26.04.1 LTS wurden alle 28 Tests,
Installation und Update mit --kiosk sowie ein vollständiger Neustart geprüft.
Bei 1280 × 800 wurden Bild, PDF, H.264-Video, Pause, Schwarzbild und
Fortsetzen getestet. Die Wiedergabe kam nach Neustart des Webdienstes,
Absturz und gezieltem Anhalten des WebKit-Prozesses selbstständig zurück.
Für die Abnahme auf dem x86-64-Mini-PC stehen noch der Offline-Dauertest,
die Monitorverbindung nach Aus- und Einschalten sowie der Wiederanlauf
nach einer Stromunterbrechung aus.
