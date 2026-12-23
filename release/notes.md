Erstes offizielles Release von ApoDisplay für Ubuntu Server 26.04 LTS (ARM64 und amd64).

- Einrichtung von Webverwaltung, Vollbildanzeige und Autostart in einem Schritt
- Manuelle Updates mit Prüfsummenvergleich, Datensicherung und Wiederherstellung bei Fehlern
- Offline-Installation bei bereits vorhandenen Ubuntu-Paketen

### Installation oder Wechsel von 0.7.1

```sh
curl -fsSL https://github.com/Bigwebwasher/ApoDisplay/releases/download/v0.8.0/install.sh | sudo bash
```

Der Befehl führt das Release-Skript mit Administratorrechten aus. Bitte die Quelle prüfen und das Erstpasswort sicher aufbewahren. Für USB-Installationen die angehängte Datei **install.sh** verwenden.

### Ab Version 0.8.0

```sh
apodisplay version
apodisplay check-update
sudo apodisplay update
```

Die Neuinstallation mit anschließendem Neustart wurde unter ARM64 getestet. Der Praxistest auf x86-64 steht noch aus. Die Verwaltung verwendet lokales HTTP und gehört in ein vertrauenswürdiges Netz.

[Anleitung](https://github.com/Bigwebwasher/ApoDisplay/blob/v0.8.0/README.md) · [Versionshistorie](https://github.com/Bigwebwasher/ApoDisplay/blob/v0.8.0/CHANGELOG.md)

SHA-256 für install.sh: `d11748eb7cd6c17b8887710319bcbb12869be0aa8c50c15f25c903a73199c967`
