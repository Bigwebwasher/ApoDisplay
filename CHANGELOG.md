# Versionshistorie

## 0.9.1

- Bei ausbleibendem oder abgebrochenem Angebotsabruf das Neuladen der Verwaltungsseite begrenzen und einen erneuten Versuch ermöglichen.
- Die Fälligkeit alle fünf Minuten prüfen. Manuelle Abrufe starten weiterhin sofort. Für die Verarbeitung stehen bis zu zehn Minuten zur Verfügung.
- Lange Produkttitel ohne produktspezifische Umschreibungen aufteilen.
- Gemeinsame Grenzwerte und Gestaltungseinstellungen zentral pflegen und überholte Leerzustände entfernen.

## 0.9.0

**Monatsangebote (Alpha)** – Die optionale Shopintegration ist experimentell. [Grenzen und Verhalten bei Ausfällen](docs/MONATSANGEBOTE.md)

- Monatsangebote über die Shop-Adresse von meineapotheke.de abrufen, lokal als Folien erzeugen und vor der Anzeige prüfen.
- Pro Durchlauf ein zufälliges Angebot mit einstellbarer Position und Dauer zeigen.
- Einzelne Angebote löschen, erneut laden oder die gesamte Quelle entfernen.
- Den Bestand täglich um 03:00 Uhr aktualisieren und die Anzeige bei Ausfällen und zum Monatswechsel zeitlich begrenzen.
- Angebotsdaten und Produktbilder in ZIP-Sicherungen aufnehmen. Ältere Sicherungen bleiben lesbar.

## 0.8.7

- Zwei Sekunden nach dem Öffnen des Kioskfensters bewegt `wlrctl` den Mauszeiger einmalig nach rechts unten. Der transparente Zeiger bleibt aktiv.
- Der Installer ergänzt `wlrctl` nur bei Installationen mit lokaler Anzeige.

## 0.8.6

- Mauszeiger auch beim Start der lokalen Vollbildanzeige ausblenden. Die Mausbedienung der Webverwaltung bleibt unverändert.

## 0.8.5

- GTK und WebKit greifen in der lokalen Kiosksitzung nicht mehr auf den fehlenden Barrierefreiheitsbus zu.
- Hinweise in Mediathek, Wiedergabeliste und Datensicherung neutral formuliert.

## 0.8.4

- Schlankere Kiosk-Neuinstallation ohne zusätzliches GStreamer-Paket `gstreamer1.0-plugins-bad`.
- Bestehende Ubuntu-Pakete bleiben installiert.
- Nach erfolgreichen Updates die zwei neuesten ab 0.8.4 markierten Updatesicherungen aufbewahren. Manuelle ZIPs und ältere unmarkierte Sicherungen bleiben erhalten.
- Keine zusätzlichen `.previous`-Programmordner mehr anlegen. Den alten Migrationsweg aus dem internen Installer entfernen.

## 0.8.3

- Der Installer fordert Administratorrechte bei Bedarf selbst an.
- Bei der Dienstprüfung entfallen zwei irrelevante XFS-Hinweise und die Ausgabe neu angelegter systemd-Verknüpfungen.

## 0.8.2

- Den Webdienst ohne ungenutzten Gunicorn-Steuersocket starten.
- Bei fehlender Webantwort den Dienst einmal neu starten und erneut prüfen.
- Fehler beim Start von Webdienst und Anzeige getrennt melden.
- Mit `apodisplay update` bei Bedarf automatisch Administratorrechte anfordern.

## 0.8.1

- Unter „System“ nach stabilen Releases suchen, Änderungen lesen und Updates bestätigen.
- Verfügbare Updates am grünen Punkt in der Navigation erkennen.
- Fortschritt verfolgen und nach einem Dienstneustart automatisch wieder verbinden.
- Terminalbefehle zum Abschalten, Einschalten und zur Diagnose nachschlagen.

## 0.8.0

- Einzelnes Installationspaket für Ubuntu Server 26.04 LTS auf ARM64 und amd64.
- Installation mit Kiosk oder nur Webdienst, optional offline.
- Versionsabfrage und manuelle Updates über stabile GitHub-Releases.
- Updatesicherung mit automatischer Wiederherstellung bei Installationsfehlern.

## 0.7.1

- Lokale Anzeige im Terminal und im Webbereich „Bildschirm“ steuern.
- Autostart und laufende Wiedergabe getrennt schalten.
- Mindestlänge für neue Verwaltungspasswörter auf zehn Zeichen setzen.

## 0.7.0

- Vollbildanzeige mit Cage und WebKitGTK ohne Desktopumgebung.
- Optionaler automatischer Start und Wiederanlauf bei Ausfällen.

## 0.6.0

- Medien einschließlich Wiedergabedateien und Vorschaubildern löschen.
- Sicherung, Wiederherstellung und Wiedergabe überarbeitet.
