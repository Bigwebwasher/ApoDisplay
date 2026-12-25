# Monatsangebote · Alpha

> **Nur für mea-Shops auf [meineapotheke.de](https://www.meineapotheke.de/).** Der Import wurde ausschließlich auf dieser Plattform getestet. Andere Shopsysteme werden nicht unterstützt.

**Stand 0.9.1.** Die Integration ist experimentell und benötigt weitere Praxistests. Sie liest öffentlich zugängliche Shopseiten aus. Änderungen am Seitenaufbau können den Import unterbrechen. Der Shop liefert kein verbindliches Enddatum. **„Angebote aktuell“ bestätigt einen erfolgreichen Abruf, keine Prüfung der Preise oder der Aktion durch die Apotheke.**

## Einrichtung und Kontrolle

1. Unter **Angebote** die vollständige Shop-Startseite im Format `https://www.meineapotheke.de/shop/<shopname>/` eintragen. **Angebote abrufen** startet den ersten Import.
2. Shop, Artikel, Packungsgrößen, Bilder, Preise und Verfügbarkeit in der Liste und der **Vorschau** prüfen. Artikel mit dem Hinweis **Verfügbarkeit prüfen** können trotzdem erscheinen. Ungeeignete Angebote einzeln löschen.
3. In der **Wiedergabeliste** den Eintrag **Monatsangebote** einschalten, positionieren und die Dauer festlegen. Jeder Durchlauf zeigt ein zufälliges Angebot. Bei mehreren Produkten vermeidet die Anzeige eine direkte Wiederholung. Auch ohne weitere Medien wechselt das Motiv. Ein einzelnes Angebot bleibt dann stehen.

Neue Daten werden automatisch übernommen. Es gibt keine manuelle Freigabe vor jeder Aktualisierung. Für eine Prüfung vor der Anzeige den Eintrag vorab ausschalten und erst nach der Kontrolle wieder aktivieren. Der Abruf läuft dabei weiter.

In der Angebotsvorschau blättern **←** und **→** zwischen den Folien. **Esc** schließt die Vorschau. [Alle Tastenkürzel](PROJEKT.md#tastenkürzel)

## Wann wird aktualisiert?

Alle Zeiten beziehen sich auf **Europe/Berlin** einschließlich Sommer- und Winterzeit. Die Uhr des Mini-PCs muss stimmen.

| Situation | Verhalten |
| --- | --- |
| Keine Quelle eingerichtet | Kein Kontakt zum Shop. |
| Erster Abruf oder **Jetzt aktualisieren** | Der Mini-PC fordert sofort einen Abruf an. Die Pause am Monatsersten hat Vorrang. |
| Erfolgreicher Abruf | Nächster regulärer Termin um 03:00 Uhr. Auch ein unveränderter, vollständig geladener Bestand zählt als Erfolg. |
| Mini-PC zum Termin ausgeschaltet | Nach dem Start prüft der Timer, ob ein Abruf überfällig ist. Versäumte Termine werden nicht einzeln nachgespielt. |
| Monatswechsel | Ab 00:00 Uhr sind die Angebote des Vormonats gesperrt. Am Ersten bis 03:00 Uhr pausieren auch manuelle Abrufe. Erst ein erfolgreicher Abruf ab 03:00 Uhr kann die Anzeige wieder freigeben. |

**Beispiel:** Der letzte erfolgreiche Abruf war am 30. April um 03:00 Uhr. Auch bei einem Internetausfall endet die Anzeige am 1. Mai um 00:00 Uhr. Schlägt der Abruf um 03:00 Uhr fehl, bleiben die Angebote ausgeblendet. Liefert der Shop um 03:00 Uhr noch die Aprilpreise, kann ApoDisplay das nicht erkennen. In diesem Fall den Eintrag ausschalten, später **Jetzt aktualisieren** wählen und die Preise erneut prüfen.

## Was passiert bei Fehlern?

| Ereignis | Anzeige und nächster Schritt |
| --- | --- |
| Internet fehlt, Shop nicht erreichbar oder Daten unvollständig | Der letzte vollständig gespeicherte Bestand bleibt erhalten. Der nächste Versuch ist eine Stunde nach dem Fehler oder zum nächsten regulären Termin fällig, je nachdem, was früher eintritt. Die Monatspause gilt weiterhin. |
| Noch kein erfolgreicher Abruf | Keine Angebotsfolie. Die Wiederholungsversuche laufen weiter. |
| Letzter Erfolg liegt 48 Stunden zurück oder der Monat endet | Das frühere Ereignis beendet die Anzeige. Eine fehlgeschlagene Aktualisierung verlängert die Frist nicht. Die gespeicherten Daten werden allein durch den Fristablauf nicht gelöscht. |
| Shop meldet ausdrücklich null Artikel | Die Anzeige pausiert sofort. Der bisherige Bestand bleibt zunächst gespeichert. Erst eine weitere gültige Leermeldung frühestens eine Stunde später löscht ihn. Bei Fehlern bleibt die Anzeige gesperrt. Ein erfolgreicher Abruf mit Produkten beendet die Pause. |
| Manueller Auftrag startet nicht | Nach einer Minute beendet die Angebotsseite das automatische Neuladen und zeigt „Abruf unterbrochen“. **Jetzt aktualisieren** kann den Auftrag erneut anfordern. Auch der nächste Timerlauf prüft den offenen Auftrag. |
| Laufender Abruf bricht ohne Rückmeldung ab | Der Dienst darf bis zu zehn Minuten laufen. Spätestens danach endet das automatische Neuladen mit einem Hinweis. Ein manueller Versuch ist wieder möglich. Der automatische Ersatztermin ist eine Stunde nach Start fällig. |
| Angebotsfolie lässt sich lokal nicht laden | Der Player verwirft den Ladeversuch nach spätestens acht Sekunden und überspringt den Eintrag kurzzeitig. Das löst keinen neuen Shopabruf aus. |

Andere aktive Medien laufen weiter. Ohne zusätzliches Medium gibt es bei gesperrten oder fehlenden Angeboten keinen Ersatzinhalt. Der Player prüft die Ablaufzeit auch lokal.

## Löschen, Shopwechsel und Sicherungen

- **Löschen** entfernt das Produkt samt Bild und Folie. Die PZN bleibt für Folgeabrufe gesperrt. Fehlt sie in einem späteren erfolgreichen, nicht leeren Shopbestand, entfällt die Sperre. Eine reine Leermeldung hebt die Sperren nicht auf.
- **Gelöschte erneut laden** hebt alle Sperren auf und fordert einen neuen Abruf an. Sind alle Produkte ausgeblendet, bleibt die Anzeige bis zu einem verfügbaren Angebot leer oder spielt andere Medien.
- **Quelle und Angebote entfernen** beendet den Abruf und entfernt Shop, Angebote, Bilder und Sperren. Anschließend kann eine andere Shop-Adresse eingetragen werden. Bereits erstellte Sicherungen bleiben erhalten.
- Eine ZIP-Sicherung ab 0.9.0 enthält Quelle, Abrufzeiten, ausstehende Leerbestätigung, Produkte, Bilder, Sperren und den Wiedergabelisteneintrag. Die Folien werden beim Wiederherstellen lokal neu erzeugt. Die ursprüngliche Frist gilt weiter. Ist der nächste Abruf überfällig, greift der Timer.
- Beim Einspielen einer Sicherung aus 0.8.7 bleiben die vorhandenen Shopdaten erhalten. Der Eintrag wird deaktiviert und ans Listenende gestellt.

## Technischer Ablauf und Diagnose

Der Timer prüft alle fünf Minuten lokal die Fälligkeit. Automatische Abrufe starten beim ersten Prüftermin ab Fälligkeit. Ein manueller Auftrag weckt den Dienst über eine Datei. Nur der Abrufdienst benötigt für die Angebote ausgehende HTTPS-Verbindungen zu `www.meineapotheke.de` und `image.live.productservice.production.curacado.cloud`.

1. Der Dienst sucht genau eine Kategorie „Monatsangebote“ und liest die strukturierten Produktdaten aller verlinkten Seiten. Er prüft unter anderem Shop, Anbieter, Gesamtzahl, PZN und EUR-Preise. Fehlende Seiten, widersprüchliche Produkte, mehr als 40 Seiten oder über 300 Produkte brechen den Import ab.
2. Für jedes nicht gesperrte Produkt wird bevorzugt das Bild der Detailseite geladen. Bei einem Fehler versucht der Dienst das Vorschaubild der Liste. Funktioniert auch dieses nicht, scheitert der gesamte Import. Für Netzwerkoperationen gilt ein Timeout von 12 Sekunden. Die Größenlimits betragen 4 MB je HTML-Seite und 3 MB sowie 10 Megapixel je Quellbild.
3. Die Folien entstehen lokal. Erst nach vollständiger Verarbeitung ersetzt eine Datenbanktransaktion den Bestand in `/var/lib/apodisplay/angebote.sqlite`. Bei einem Speicherfehler bleibt der vorherige Bestand erhalten. Hat sich die Quelle oder die Liste während des Abrufs geändert, wird das überholte Ergebnis verworfen.

Unter **Angebote** stehen Status, letzter Erfolg und nächster Termin. Bei Problemen zuerst Systemzeit, Internetzugang und die Shopseite prüfen. Danach den Dienst und das Protokoll kontrollieren.

```sh
systemctl status apodisplay-offers.timer apodisplay-offers.path --no-pager
sudo journalctl -u apodisplay-offers.service -n 30 --no-pager
```

Zwischen zwei Läufen ist der Zustand `inactive` normal.

[Zurück zur Übersicht](../README.md) · [Betrieb und Wartung](PROJEKT.md#betrieb-und-wartung)
