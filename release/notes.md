## Monatsangebote (Alpha)

**Nur für mea-Shops auf [meineapotheke.de](https://www.meineapotheke.de/).** Der Import wurde ausschließlich auf dieser Plattform getestet. Andere Shopsysteme werden nicht unterstützt. Die Integration ist experimentell. Preise und Verfügbarkeit vor dem Einschalten und nach jedem Angebotswechsel prüfen.

Bleibt ein manueller Auftrag ohne Rückmeldung, beendet die Verwaltung nach einer Minute das automatische Neuladen und bietet einen neuen Versuch an. Ein laufender Abruf hat bis zu zehn Minuten Zeit. Lange Produktnamen werden ohne produktspezifische Umschreibungen aufgeteilt.

Der Mini-PC prüft alle fünf Minuten lokal, ob ein Abruf fällig ist. Die tägliche Aktualisierung um 03:00 Uhr deutscher Ortszeit und der sofortige manuelle Abruf bleiben erhalten. [Zeitplan und Verhalten bei Ausfällen](https://github.com/Bigwebwasher/ApoDisplay/blob/main/docs/MONATSANGEBOTE.md)

## Wartung und Update

Gemeinsame Grenzwerte und Gestaltungseinstellungen sind zentral definiert. Überholte Leerzustände der Wiedergabeliste wurden entfernt.

Vor dem Update eine ZIP-Sicherung herunterladen. Die Installation erfolgt unter **System → Software-Update** oder im Terminal mit `apodisplay update`.
