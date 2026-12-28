# ApoDisplay

ApoDisplay spielt Bilder, PDFs und Videos auf einem Mini-PC im Vollbild ab. Die Wiedergabeliste lässt sich im Browser über das lokale Netzwerk verwalten. Eigene Medien laufen auch ohne Internet. Nach einem Neustart startet die Anzeige automatisch.

[Handbuch](docs/PROJEKT.md) · [Tastenkürzel](docs/PROJEKT.md#tastenkürzel) · [Terminalbefehle](docs/PROJEKT.md#terminalbefehle) · [Fehlersuche](docs/PROJEKT.md#dienste-und-diagnose) · [Versionshistorie](CHANGELOG.md) · [MIT-Lizenz](LICENSE)

| Wiedergabeliste | Bildschirmsteuerung |
| :---: | :---: |
| [![Wiedergabeliste mit deaktivierten Monatsangeboten, Anzeigedauer und Bildschirmvorschau](docs/screenshots/wiedergabeliste.png)](docs/screenshots/wiedergabeliste.png) | [![Bildschirmsteuerung mit Pause, Schwarzbild, Übergang, Logo und Kioskstart](docs/screenshots/bildschirm.png)](docs/screenshots/bildschirm.png) |

## Installation

Benötigt werden Ubuntu Server 26.04 LTS (ARM64 oder x86-64), ein Grafikausgang, Python 3, systemd, `curl`, Internetzugang und sudo-Rechte. Die Installation erfolgt direkt auf dem System ohne Desktopumgebung.

Der folgende Befehl lädt den [aktuellen Installer](https://github.com/Bigwebwasher/ApoDisplay/releases/latest) und führt ihn mit Administratorrechten aus. Vor der Ausführung die Quelle prüfen. Bei der sudo-Abfrage gilt das Ubuntu-Passwort.

```sh
curl -fsSL https://github.com/Bigwebwasher/ApoDisplay/releases/latest/download/install.sh | bash
```

**Initialpasswort** – Bei der ersten Installation steht das zufällige Passwort im Terminal oder SSH-Fenster direkt unter **Erstes Verwaltungspasswort (bitte sicher aufbewahren)**. Es gibt kein Standardpasswort. [Passwort nachschlagen oder zurücksetzen](docs/PROJEKT.md#initialpasswort)

## Erste Schritte

1. Im lokalen Netz `http://SERVER-IP:8080/` mit der IP-Adresse des Mini-PCs öffnen. Die Adresse zeigt `hostname -I` an.
2. Anmelden und unter **System** das Passwort ändern.
3. In der **Mediathek** eine Datei hochladen und **Zur Liste** wählen.
4. In der **Wiedergabeliste** das Medium einschalten, die Dauer einstellen und die Reihenfolge per Drag & Drop festlegen. Der Bildschirm übernimmt Änderungen automatisch.

Die Verwaltung nutzt unverschlüsseltes HTTP. Die Anzeige unter `/display` und aktive Medien sind ohne Anmeldung erreichbar. ApoDisplay nur in einem vertrauenswürdigen lokalen Netz betreiben.

## Monatsangebote

> **Alpha · Nur für mea-Shops auf [meineapotheke.de](https://www.meineapotheke.de/).** Der Import wurde ausschließlich auf dieser Plattform getestet. Andere Shopsysteme werden nicht unterstützt.

Der automatische Abruf kann ausfallen oder veraltete Preise übernehmen. Vor dem Einschalten und nach jedem Angebotswechsel die Vorschau mit den gültigen Angeboten der Apotheke abgleichen.

Unter **Angebote** die Shop-Adresse eintragen und **Angebote abrufen** wählen. Nach der Prüfung den Eintrag **Monatsangebote** in der Wiedergabeliste aktivieren. Pro Durchlauf erscheint ein zufälliges Angebot.

Der Abruf benötigt Internet. Lokal gespeicherte Angebote bleiben bei einem Ausfall höchstens 48 Stunden ab dem letzten erfolgreichen Abruf sichtbar, längstens bis zum Monatsende. Für die Zeit ohne Angebote mindestens ein eigenes Medium aktiv lassen.

[Einrichtung, Aktualisierungszeiten und Ausfälle](docs/MONATSANGEBOTE.md)

## Sicherung und Updates

Vor einem Update unter **System → Datensicherung** eine ZIP-Sicherung erstellen, herunterladen und außerhalb des Mini-PCs aufbewahren. Anschließend unter **System → Software-Update** nach Updates suchen und die Installation bestätigen. Alternativ lässt sich das Update im Terminal installieren.

```sh
apodisplay update
```

[Offline-Installation und ältere Versionen](docs/PROJEKT.md#version-und-aktualisierung-im-terminal) · [Sicherung wiederherstellen](docs/PROJEKT.md#bildschirm-und-system) · [Kiosk anhalten und starten](docs/PROJEKT.md#terminalbefehle)

## KI bei der Entwicklung

Große Teile des Quellcodes, der Tests und der Dokumentation wurden mit OpenAI Codex erstellt und überarbeitet. Die Projektleitung legt die Anforderungen fest, führt Praxistests durch und entscheidet über Veröffentlichungen. Für die Wiedergabe und den Import der Monatsangebote ist kein KI-Dienst erforderlich.
