## Software-Updates in der Webverwaltung

- Unter **System → Software-Update** nach neuen Versionen suchen und die Änderungen lesen.
- Ein grüner Punkt neben „System“ zeigt an, dass ein Update verfügbar ist.
- Die Installation bestätigen und den Fortschritt verfolgen. Die Seite verbindet sich nach dem Dienstneustart automatisch wieder.

ApoDisplay kontaktiert GitHub nur auf Anforderung. Die Webverwaltung benötigt keine sudo-Rechte.

## Von 0.8.0 aktualisieren

Vor dem Update eine Sicherung herunterladen. Die Anzeige und die Verwaltung werden kurz unterbrochen.

```sh
sudo apodisplay update
```

## Neu installieren

```sh
curl -fsSL https://github.com/Bigwebwasher/ApoDisplay/releases/download/v0.8.1/install.sh | sudo bash
```

Der Befehl führt das Installationsskript mit Administratorrechten aus. Nur bei Vertrauen in die Quelle verwenden.

[Alle Terminalbefehle](https://github.com/Bigwebwasher/ApoDisplay/blob/v0.8.1/README.md#terminalbefehle) · [Dienste und Diagnose](https://github.com/Bigwebwasher/ApoDisplay/blob/v0.8.1/PROJEKT.md#dienste-und-diagnose)

SHA-256 für install.sh: `4802c91b16f23990b0a8e341e98914dee0bf2cc9e14dcd0798b6c0c74eb38d7d`
