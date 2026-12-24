## Update von 0.8.0 oder 0.8.1

Vorher eine externe Datensicherung anlegen. Im Terminal einmalig folgenden Befehl verwenden

```sh
sudo apodisplay update
```

Ab 0.8.2 reicht `apodisplay update`. Bei Bedarf fragt sudo nach dem Ubuntu-Passwort.

## Änderungen

- Der Webdienst startet ohne den ungenutzten Gunicorn-Steuersocket.
- Antwortet der Webdienst beim Update nicht, startet der Installer ihn einmal neu und prüft erneut. Schlägt auch der zweite Versuch fehl, greift die automatische Wiederherstellung.
- Fehlermeldungen unterscheiden zwischen Webdienst und lokaler Anzeige.
