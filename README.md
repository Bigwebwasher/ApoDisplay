# ApoDisplay

**Digitale Anzeigetafel für Apotheken und kleine Betriebe** · [MIT-Lizenz](LICENSE)

Ein Mini-PC spielt Bilder, PDF-Seiten und Videos auf dem angeschlossenen
Bildschirm ab. Das Team verwaltet die Wiedergabeliste über den Browser
im lokalen Netz. Änderungen übernimmt die Anzeige automatisch. Für den
laufenden Betrieb ist keine Internetverbindung erforderlich.

## Funktionen

- Bilder, PDFs und Videos per Drag & Drop hochladen
- Reihenfolge, Dauer, Übergänge und Logo im Browser festlegen
- Wiedergabe pausieren, Schwarzbild einschalten und den Kiosk steuern
- Lokale ZIP-Sicherungen erstellen, herunterladen und wiederherstellen
- Vollbild mit Cage und WebKitGTK ohne vollständige Desktopumgebung

## Erste Schritte

Getestet auf Ubuntu Server 26.04.1 LTS in einer ARM64-VM. Der Dauertest
auf dem physischen x86-64-Mini-PC steht noch aus.

```sh
git clone https://github.com/Bigwebwasher/ApoDisplay.git
cd ApoDisplay
```

Die [Installationsanleitung](PROJEKT.md#neuinstallation-und-update) beschreibt die
benötigten Ubuntu-Pakete und die Installation des Webdienstes. Für einen
angeschlossenen Bildschirm zusätzlich die [Kioskeinrichtung](PROJEKT.md#kiosk-auf-einem-dedizierten-server)
durchführen. Das Erstpasswort beim Installieren sicher aufbewahren.

1. Im Browser `http://SERVER-IP:8080/` mit der Adresse des Mini-PCs öffnen.
2. In der Mediathek ein Medium hochladen und zur Liste hinzufügen.
3. In der Wiedergabeliste den Eintrag einschalten. Die Anzeige läuft unter
   `http://SERVER-IP:8080/display`.

**Netzwerkhinweis** · Die Verwaltung verwendet unverschlüsseltes HTTP.
Nur in einem vertrauenswürdigen lokalen Netz betreiben. Die Anzeige und
aktive Wiedergabedateien sind dort ohne Anmeldung erreichbar.

[Bedienung](PROJEKT.md#bedienung) · [Terminalbefehle](PROJEKT.md#lokale-anzeige-steuern) · [Tests](PROJEKT.md#tests) · [Versionshistorie](CHANGELOG.md)

Made by Alex mit ☕ ❤️ 🤖
