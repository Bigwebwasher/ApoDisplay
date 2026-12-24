## Schlankere Installation und weniger Speicherbedarf bei Updates

- Kiosk-Neuinstallationen kommen ohne das Zusatzpaket `gstreamer1.0-plugins-bad` aus. Bereits installierte Ubuntu-Pakete bleiben erhalten.
- Beim Programmwechsel entstehen keine zusätzlichen `.previous`-Ordner mehr. Der alte Migrationsweg entfällt.
- Ab 0.8.4 markiert der Installer die Sicherung nach einem erfolgreichen Update und behält die zwei neuesten markierten Sicherungen. Ältere unmarkierte Sicherungen, manuelle ZIPs und fehlgeschlagene Versuche bleiben erhalten.

## Aktualisieren

Vorher eine externe Sicherung anlegen. Unter **System → Software-Update** auf **Nach Updates suchen** klicken und die Installation bestätigen. Alternativ ab 0.8.2 im Terminal `apodisplay update` verwenden.
