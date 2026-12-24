## Neuinstallation

```sh
curl -fsSL https://github.com/Bigwebwasher/ApoDisplay/releases/latest/download/install.sh | bash
```

Der Installer fordert Administratorrechte selbst an. Bei Bedarf fragt sudo nach dem Ubuntu-Passwort. Das gilt auch bei der Installation von einem USB-Stick.

## Änderungen

- Bei der Dienstprüfung entfallen die Hinweise zu CPUAccounting aus zwei XFS-Systemdateien. Die Prüfung der Abhängigkeiten bleibt aktiv.
- Beim Aktivieren der Dienste werden erfolgreiche Verknüpfungen nicht mehr einzeln ausgegeben.

## Bestehende Installation

Unter **System → Software-Update** nach Updates suchen oder ab 0.8.2 im Terminal `apodisplay update` verwenden. Bei 0.8.0 und 0.8.1 einmalig `sudo apodisplay update` ausführen.
