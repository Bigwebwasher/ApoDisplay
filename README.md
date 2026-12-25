# ApoDisplay

**Digitale Anzeigetafel für Apotheken und kleine Betriebe** · [MIT-Lizenz](LICENSE)

Mit ApoDisplay lassen sich Bilder, Videos und PDFs im Browser verwalten
und zu einer Wiedergabeliste zusammenstellen. Der Mini-PC übernimmt
Änderungen automatisch und spielt die Inhalte im Vollbild in einer
Endlosschleife ab. Verwaltung und Wiedergabe funktionieren im lokalen
Netz auch ohne Internetverbindung.

## Funktionen

- Monatsangebote von meineapotheke.de automatisch als Folien einblenden
- Bilder, PDFs und Videos per Drag & Drop hochladen
- Reihenfolge, Dauer, Übergänge und Logo im Browser festlegen
- Wiedergabe pausieren, Schwarzbild einschalten und den Kiosk steuern
- Lokale ZIP-Sicherungen erstellen, herunterladen und wiederherstellen
- Vollbild mit Cage und WebKitGTK ohne vollständige Desktopumgebung

## Installation

**Voraussetzungen** · Ubuntu Server 26.04 LTS (ARM64 oder x86-64),
Python 3 und systemd. Für den Kiosk wird ein Grafikausgang benötigt.

Für die Online-Installation wird `curl` benötigt. Weitere Voraussetzungen
sind eine Internetverbindung und sudo-Rechte.
Der Befehl lädt das [aktuelle stabile Release](https://github.com/Bigwebwasher/ApoDisplay/releases/latest)
und führt dessen Installer mit Administratorrechten aus. Vor der Ausführung
die Vertrauenswürdigkeit der Quelle prüfen.

```sh
curl -fsSL https://github.com/Bigwebwasher/ApoDisplay/releases/latest/download/install.sh | bash
```

Der Installer fordert die nötigen Rechte selbst an.
Bei einer Passwortabfrage durch sudo ist das Ubuntu-Passwort erforderlich.
Während der Eingabe zeigt das Terminal keine Zeichen an.

Der Installer richtet fehlende Pakete, Webverwaltung und Vollbildanzeige
mit Autostart ein. Bei Updates bleiben bereits installierte Ubuntu-Pakete erhalten.

### Initialpasswort

Bei der Erstinstallation erzeugt ApoDisplay ein zufälliges Passwort für die
Webverwaltung. **Es steht im Installationsterminal direkt unter dieser Zeile**

```text
Erstes Verwaltungspasswort (bitte sicher aufbewahren)
```

Bei einer Installation per SSH erscheint das Passwort im SSH-Fenster.
Am Mini-PC führt **Strg + Alt + F1** von der Vollbildanzeige zurück zur
ersten Konsole. **Strg + Alt + F7** öffnet wieder die Anzeige.

Das Initialpasswort sicher aufbewahren. Es dient zur ersten Anmeldung unter
`http://SERVER-IP:8080/`. Unter **System → Passwort ändern** lässt sich
ein neues Passwort festlegen. Es gibt kein Standardpasswort.

[Initialpasswort nachschlagen oder zurücksetzen](PROJEKT.md#initialpasswort)

### Erste Schritte

1. Im Browser `http://SERVER-IP:8080/` mit der Adresse des Mini-PCs öffnen.
2. In der Mediathek ein Medium hochladen und zur Liste hinzufügen.
3. In der Wiedergabeliste den Eintrag einschalten. Die Anzeige läuft unter
   `http://SERVER-IP:8080/display`.

**Netzwerkhinweis** · Die Verwaltung verwendet unverschlüsseltes HTTP.
Nur in einem vertrauenswürdigen lokalen Netz betreiben. Die Anzeige und
aktive Wiedergabedateien sind dort ohne Anmeldung erreichbar.

## Monatsangebote

1. Unter **Angebote** die vollständige Adresse der Apotheke eintragen,
   etwa im Format `https://www.meineapotheke.de/shop/<shopname>/`.
   Die Startseite des Shops genügt. **Angebote abrufen** wählen.
2. Unter **Vorschau** Produktbild, Preis und Darstellung prüfen.
3. In der **Wiedergabeliste** den Eintrag **Monatsangebote** einschalten,
   positionieren und die Anzeigedauer festlegen.

Bei jedem Durchlauf erscheint ein zufälliges Angebot. Sind mehrere verfügbar,
wechselt das Motiv auch dann, wenn nur die Monatsangebote aktiv sind.
Das Ausschalten in der Wiedergabeliste stoppt die Anzeige. **Quelle und
Angebote entfernen** beendet auch den Abruf und löscht den lokalen Bestand.

### Aktualisierung und Internetausfall

Der Mini-PC lädt Angebote und Bilder bei der Einrichtung und täglich um
**03:00 Uhr deutscher Ortszeit**. Die Folien entstehen lokal. Bei einem
Abruffehler ist spätestens nach einer Stunde ein neuer Versuch fällig, außer
während der Pause zum Monatswechsel.

Gespeicherte Angebote bleiben höchstens 48 Stunden seit dem letzten
erfolgreichen Abruf sichtbar, längstens bis zum Monatsende. Am Ersten
pausiert der Abruf von 00:00 bis 03:00 Uhr. Erst ein erfolgreicher Abruf
ab 03:00 Uhr gibt die neuen Folien frei. Der Shop liefert kein verbindliches
Enddatum. Bei verspäteter Umstellung kann er noch alte Preise melden.

Andere Medien laufen weiter. Für eine durchgehende Anzeige empfiehlt sich
mindestens ein zusätzliches lokales Medium. [Details zum Abruf](PROJEKT.md#monatsangebote)

## Datensicherung

Unter **System → Datensicherung** eine ZIP-Sicherung erstellen und extern
speichern. Sie enthält Medien, Wiedergabeliste, Anzeigeeinstellungen,
Shop-Adresse, Angebote, Bilder und die Liste ausgeblendeter Produkte.
Passwort und Sitzungen sind ausgenommen.

Zur Wiederherstellung eine lokale Sicherung unter **System** auswählen
und bestätigen. ApoDisplay sichert vorher den aktuellen Stand. Die
Wiederherstellung verlängert die Anzeigefrist der Angebote nicht.
Bei Sicherungen aus 0.8.7 bleibt die eingerichtete Quelle erhalten.
Die Anzeige der Monatsangebote ist danach ausgeschaltet.
[Externe Sicherungen einspielen](PROJEKT.md#bildschirm-und-system)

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

Die Ubuntu-Pakete müssen bereits installiert sein. Für den lokalen Kiosk
wird zusätzlich `wlrctl` benötigt. Der Installer listet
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
