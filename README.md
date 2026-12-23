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

Für einen Mini-PC mit **Ubuntu Server 26.04 LTS** auf ARM64 oder x86-64.
Die Neuinstallation und der automatische Kioskstart wurden in einer
ARM64-VM getestet. Der Praxistest auf x86-64 steht noch aus.

Für die Online-Installation braucht ihr `curl`, Internetzugang und sudo-Rechte.
Der Befehl lädt das [aktuelle stabile Release](https://github.com/Bigwebwasher/ApoDisplay/releases/latest)
und führt dessen Installer mit Administratorrechten aus. Verwendet ihn nur,
wenn ihr der Quelle vertraut.

```sh
curl -fsSL https://github.com/Bigwebwasher/ApoDisplay/releases/latest/download/install.sh | sudo bash
```

Der Installer richtet fehlende Pakete, Webverwaltung und Vollbildanzeige
mit Autostart ein. **Das einmal angezeigte Verwaltungspasswort sicher aufbewahren.**

### Erste Schritte

1. Im Browser `http://SERVER-IP:8080/` mit der Adresse des Mini-PCs öffnen.
2. In der Mediathek ein Medium hochladen und zur Liste hinzufügen.
3. In der Wiedergabeliste den Eintrag einschalten. Die Anzeige läuft unter
   `http://SERVER-IP:8080/display`.

**Netzwerkhinweis** · Die Verwaltung verwendet unverschlüsseltes HTTP.
Nur in einem vertrauenswürdigen lokalen Netz betreiben. Die Anzeige und
aktive Wiedergabedateien sind dort ohne Anmeldung erreichbar.

## Updates

Installierte Version anzeigen und auf ein neues stabiles Release prüfen:

```sh
apodisplay version
apodisplay check-update
```

Update installieren:

```sh
sudo apodisplay update
```

Der Updater prüft die SHA-256-Prüfsumme und sichert Programm und Daten.
Während der Installation sind Anzeige und Verwaltung kurz unterbrochen.
Schlägt der Programmwechsel oder der Funktionstest fehl, versucht der
Installer, den vorherigen Stand wiederherzustellen. Vor dem Update eine
externe Sicherung anlegen und [Speicherbedarf prüfen](PROJEKT.md#updatesicherung).

**Von 0.7.1 wechseln** · Führt einmal den Installationsbefehl oben aus.
Ab 0.8.0 stehen die Updatebefehle zur Verfügung. Es gibt keine automatische
Updateprüfung im Hintergrund.

### Offline installieren oder aktualisieren

Auf einem anderen Rechner die Datei [install.sh aus dem Release](https://github.com/Bigwebwasher/ApoDisplay/releases/latest/download/install.sh)
herunterladen und per USB-Stick übertragen. Im Ordner mit dieser Datei
folgenden Befehl ausführen:

```sh
sudo bash install.sh --offline
```

Die Ubuntu-Pakete müssen bereits installiert sein. Der Installer listet
fehlende Pakete auf. Für eine Erstinstallation ohne angeschlossenen
Bildschirm zusätzlich `--web-only` angeben.

[Bedienung](PROJEKT.md#bedienung) · [Terminalbefehle](PROJEKT.md#lokale-anzeige-steuern) · [Tests](PROJEKT.md#tests) · [Versionshistorie](CHANGELOG.md)
