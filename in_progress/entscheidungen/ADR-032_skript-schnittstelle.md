# ADR-032: Skript-Schnittstelle als Hülle über `Sitzung`

**Datum:** 2026-12-02 · **Status:** angenommen
**Bezug:** R-080 (Muss), R-081 (Andockstelle), R-011, O1, O13; Laborbuch 2026-11-23_betreuertermin-daniel-florian (N1), 2026-12-02_sk2-skript-schnittstelle; Pakete SK-1, SK-2, SK-5

## Kontext
Die Betreuer wünschen, dass Anwender (Institutsmitarbeiter mit guten Python-Kenntnissen) die Software aus eigenen Python-Skripten steuern: Warteschlange anlegen, Werte ändern, Trockenlauf und Messung starten, ohne direkte PSV-Einstellungen. Die Klasse `Sitzung` enthielt bereits alle Abläufe ohne Qt-Code.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Dünne Hülle `ldv_automation.skript` über `Sitzung` | kein zweiter Ablauf, alle Prüfungen der Sitzung gelten, Protokolle gleich wie aus der Oberfläche | `Sitzung` bleibt in Python technisch erreichbar |
| `Sitzung` direkt als öffentliche Schnittstelle | kein Zusatzcode | wenig skriptfreundlich (Ereigniswarteschlange, Entscheidungen, Threads selbst verwalten) |
| Eigener Befehlsinterpreter bzw. Kommandozeile | klar abgegrenzt | Anwender verlieren Python als Sprache, doppelte Logik |

Für die Anbindung an die Oberfläche wurden betrachtet: A gemeinsamer Prozess mit Live-Anzeige, B getrennter Prozess mit Beobachtung über Dateien, C Datei-Übergabe der Warteschlange.

## Entscheidung
Entscheidung des Nutzers (2026-12-01):
- Hülle `ldv_automation.skript` (`oeffne`, `SkriptSitzung` als Kontextmanager, `Durchgang`, `Politik`, `DurchgangBericht`, eigene Fehlerklassen).
- Skripte laufen eigenständig (PyCharm/Konsole); die Oberfläche hat damit nichts zu tun (keine Kette Skript → Oberfläche → PSV). Datei-Übergabe (C) bleibt als Nebenprodukt.
- Fehlerpolitik vorab (Standard: anhalten) und Live-Eingriffe am Durchgang; „Wiederholen“ nur mit Pflicht-Obergrenze, danach Abbruch.
- Kennzeichnung im Messprotokoll mit `quelle` (oberflaeche|skript) und `skript` (Pfad, SHA-256); dafür Messprotokoll Schema 3, Schema 2 bleibt lesbar.
- Messen gegen echte PSV aus Skripten bleibt gesperrt (`MessenGesperrt`), bis das Sicherheitskonzept zu R-081 entschieden ist; Härtung des Kerns erst mit R-081.
- Kein Start ohne wartende Messung; ein Durchgang gilt nur mit mindestens einer fertigen Messung als vollständig (Review SK-4R, M1).

## Begründung
Ein einziger Ablauf hält Skript- und Oberflächendurchgang gleich (Gleichheitstest gegen den Simulator); die Anwender beherrschen Python; die Sicherheitsprüfungen der Sitzung bleiben ohne Kopie wirksam.

## Konsequenzen
- Der direkte Zugriff auf `s.sitzung` ist kein unterstützter Weg; die Anleitung `software/docs/skript.md` sagt das ausdrücklich, weil er Sperren und Kennzeichnung umgeht (SK-3, Befund B1).
- Gerätezusammenbau zog nach `zusammenbau.py` um (Verhalten unverändert).
- Paketversion beim nächsten Wheel 0.3.0 (Schema 3); Termin-Unterlagen mit Prüfpunkt „Schema 2“ anpassen.
- Am Gerät nicht bestätigt.
