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
