# ApoDisplay

**Digitale Anzeigetafel für Apotheken und kleine Betriebe** · [MIT-Lizenz](LICENSE)

Mit ApoDisplay verwaltet ihr Bilder, Videos und PDFs im Browser und legt
fest, was auf dem Bildschirm in der Apotheke läuft. Ein Mini-PC übernimmt
Änderungen automatisch und spielt die Inhalte im Vollbild in einer
Endlosschleife ab. Verwaltung und Wiedergabe funktionieren im lokalen
Netz auch ohne Internet.

## Funktionen

- Bilder, PDFs und Videos per Drag & Drop hochladen
- Reihenfolge, Dauer, Übergänge und Logo im Browser festlegen
- Wiedergabe pausieren, Schwarzbild einschalten und den Kiosk steuern
- Lokale ZIP-Sicherungen erstellen, herunterladen und wiederherstellen
- Vollbild mit Cage und WebKitGTK ohne vollständige Desktopumgebung

## Installation

**Voraussetzungen** · Ubuntu Server 26.04 LTS (ARM64 oder x86-64),
Python 3 und systemd. Für den Kiosk wird ein Grafikausgang benötigt.

Für die Online-Installation braucht ihr `curl`, Internetzugang und sudo-Rechte.
Der Befehl lädt das [aktuelle stabile Release](https://github.com/Bigwebwasher/ApoDisplay/releases/latest)
und führt dessen Installer mit Administratorrechten aus. Verwendet ihn nur,
wenn ihr der Quelle vertraut.

```sh
curl -fsSL https://github.com/Bigwebwasher/ApoDisplay/releases/latest/download/install.sh | bash
```

Ab Version 0.8.3 fordert der Installer die nötigen Rechte selbst an.
Wenn sudo nach einem Passwort fragt, gebt euer Ubuntu-Passwort ein.
Während der Eingabe zeigt das Terminal keine Zeichen an.

Der Installer richtet fehlende Pakete, Webverwaltung und Vollbildanzeige
mit Autostart ein. Ab 0.8.4 benötigt eine Kiosk-Neuinstallation das
Zusatzpaket `gstreamer1.0-plugins-bad` nicht mehr. Bei einem Update
bleiben bereits installierte Ubuntu-Pakete erhalten.

### Initialpasswort

Bei der Erstinstallation erzeugt ApoDisplay ein zufälliges Passwort für die
Webverwaltung. **Es steht im Installationsterminal direkt unter dieser Zeile**

```text
Erstes Verwaltungspasswort (bitte sicher aufbewahren)
```

Bei einer Installation per SSH findet ihr das Passwort im SSH-Fenster.
Hat sich am Mini-PC bereits die Vollbildanzeige geöffnet, wechselt mit
**Strg + Alt + F1** zurück zur ersten Konsole und mit **Strg + Alt + F7**
wieder zur Anzeige.

Speichert das Passwort sicher und meldet euch damit unter
`http://SERVER-IP:8080/` an. Unter **System → Passwort ändern** könnt ihr
ein eigenes Passwort festlegen. Es gibt kein Standardpasswort.

[Initialpasswort verpasst oder vergessen?](PROJEKT.md#initialpasswort)

### Erste Schritte

1. Im Browser `http://SERVER-IP:8080/` mit der Adresse des Mini-PCs öffnen.
2. In der Mediathek ein Medium hochladen und zur Liste hinzufügen.
3. In der Wiedergabeliste den Eintrag einschalten. Die Anzeige läuft unter
   `http://SERVER-IP:8080/display`.

**Netzwerkhinweis** · Die Verwaltung verwendet unverschlüsseltes HTTP.
Nur in einem vertrauenswürdigen lokalen Netz betreiben. Die Anzeige und
aktive Wiedergabedateien sind dort ohne Anmeldung erreichbar.

## Updates

Unter **System → Software-Update** auf **Nach Updates suchen** klicken.
Bei einer neuen Version die Änderungen aufklappen, **Update installieren**
wählen und bestätigen. Die Seite verbindet sich nach dem Neustart des
Webdienstes wieder. Die Prüfung startet nur auf Anforderung.

Fehlt die Updatekarte, einmal im Terminal `sudo apodisplay update` ausführen.
Ist auch dieser Befehl noch nicht vorhanden, den Installationsbefehl verwenden.

### Update im Terminal

Installierte Version anzeigen und auf ein neues stabiles Release prüfen:

```sh
apodisplay version
apodisplay check-update
```

Update installieren

```sh
apodisplay update
```

**Bei installierter Version 0.8.0 oder 0.8.1** noch einmal
`sudo apodisplay update` verwenden. Ab 0.8.2 fordert ApoDisplay die
Administratorrechte für die Installation selbst an. Bei Bedarf fragt
sudo nach dem Ubuntu-Passwort. Versionsabfrage und Updateprüfung
benötigen keine Administratorrechte.

Der Updater prüft die SHA-256-Prüfsumme und sichert Programm und Daten.
Während der Installation sind Anzeige und Verwaltung kurz unterbrochen.
Schlägt der Programmwechsel oder der Funktionstest fehl, versucht der
Installer, den vorherigen Stand wiederherzustellen. Vor dem Update eine
externe Sicherung anlegen und [Speicherbedarf prüfen](PROJEKT.md#updatesicherung).

Ab 0.8.4 behält ApoDisplay die zwei neuesten Sicherungen erfolgreicher
Updates aus dieser und späteren Versionen. Ältere unmarkierte Sicherungen
und manuell erstellte ZIP-Dateien bleiben erhalten.

### Offline installieren oder aktualisieren

Auf einem anderen Rechner die Datei [install.sh aus dem Release](https://github.com/Bigwebwasher/ApoDisplay/releases/latest/download/install.sh)
herunterladen und per USB-Stick übertragen. Im Ordner mit dieser Datei
folgenden Befehl ausführen:

```sh
bash install.sh --offline
```

Die Ubuntu-Pakete müssen bereits installiert sein. Der Installer listet
fehlende Pakete auf. Für eine Erstinstallation ohne angeschlossenen
Bildschirm zusätzlich `--web-only` angeben.

## Terminalbefehle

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
[Auch den Webdienst abschalten, Dienste prüfen und Protokolle lesen](PROJEKT.md#dienste-und-diagnose).

[Bedienung](PROJEKT.md#bedienung) · [Terminalbefehle](#terminalbefehle) · [Tests](PROJEKT.md#tests) · [Versionshistorie](CHANGELOG.md)
