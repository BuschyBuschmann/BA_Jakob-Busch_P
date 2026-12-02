# ADR-033: Gegenseitige Betriebssperre zwischen Skript und Oberfläche

**Datum:** 2026-12-02 · **Status:** angenommen
**Bezug:** R-080, ADR-032; Laborbuch 2026-12-02_sk2-skript-schnittstelle; Pakete SK-2, SK-5

## Kontext
Skript und Oberfläche laufen als getrennte Prozesse auf demselben Messrechner. Werte und Messungen dürfen nicht über beide Wege gleichzeitig laufen (Entscheidung des Nutzers 2026-12-01).

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Betriebssystem-Dateisperre (flock bzw. `msvcrt.locking`) plus Inhalt „gehalten/frei“ mit Halter | Sperre endet mit dem Prozess, Halter sichtbar, verwaiste Sperre erkennbar | Windows-Zweig unter Linux nicht testbar |
| Sperrdatei mit Prozess-ID-Prüfung | einfach | Wiederverwendung von Prozess-IDs, Gefahr stiller Übernahme |
| Benannter Mutex | robust unter Windows | keine Angabe zum Halter, unter Linux nicht testbar |
| Lokaler Socket | prozessübergreifend | Firewall, Portkonflikte |
| Sperre im Messdaten-Ordner | sichtbar bei den Daten | Ordner je Sitzung verschieden, ggf. Netzlaufwerk |

## Entscheidung
- Dateisperre des Betriebssystems mit Inhalt „gehalten/frei“ (Prozess-ID, Startzeit, Skriptpfad bzw. „Oberfläche“), Ort im Benutzerordner, **pro Windows-Benutzer** (Nutzer, 2026-12-01).
- Gilt **nur bei Verbindung mit echter PSV** (Nur lesen, Trockenlauf, Messen); Simulator-Verbindungen nehmen und prüfen die Sperre nicht (Nutzer, 2026-12-01).
- Fail-closed: fremde, verwaiste oder unklare Sperre verhindert die PSV-Verbindung; die Oberfläche zeigt „Gesperrt: Skript läuft (…)“ und sperrt die Bedienung.
- Bei Gerät unklar oder misslungenem Beenden bleibt die Sperre gesetzt und gilt danach als verwaist; Aufheben nur gezielt über `python -m ldv_automation sperre --aufheben`, nie bei lebender Sperre und nicht aus Skripten.
- Beim Schließen der Oberfläche erst trennen, dann Threads beenden, dann Sperre freigeben (Review SK-4R, m2).

## Begründung
Die Dateisperre endet mit dem Prozess und verhindert stilles Übernehmen; der Inhalt macht den Halter sichtbar. Pro Benutzer genügt, weil am Messrechner unter einem Konto gearbeitet wird.

## Konsequenzen
- Der Windows-Zweig (`msvcrt.locking`, Benutzerordner) ist am Messrechner zu prüfen (Prüfanleitung offen).
- Ein offenes Fenster im Simulator-Betrieb blockiert keine Skripte.
