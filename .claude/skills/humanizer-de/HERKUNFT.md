# Herkunft und Anpassung

- Quelle: Ordner `humanizer-de-main` (vom Nutzer am 2026-12-02 hochgeladen), Skill „Humanizer (Deutsch)“ Version 5.23.0, MIT-Lizenz (siehe `LICENSE`, `NOTICE`); Upstream laut Metadaten https://github.com/marmbiz/humanizer-de.
- Übernommen: `SKILL.md`, `references/`, `assets/checkliste-ki-tells.md` (nach `references/`) und die Prüfskripte ohne Zusatzpakete.
- Nicht übernommen (Entscheidung Orchestrator nach Durchsicht, 2026-12-02):
  - `scripts/humanizer_two_pass.py`: ruft externe KI-Kommandozeilen (claude/codex) per Unterprozess mit Budget auf und schreibt Dateien.
  - `scripts/bench.py`, `run_review_eval.py`, `build_cowork_zip.py`, `fp_corpus_report.py`: Entwicklungswerkzeuge.
  - `tests/`, `dist/`, `agents/`, `docs/`, Bilder, Repository-Verwaltung.
- Prüfskripte: werden nur nach ausdrücklicher Freigabe durch den Nutzer ausgeführt. Bis dahin arbeitet der Skill nur mit Katalog und Regeln.
- Im Projekt gilt der Skill im Modus **Formal**; die Thesis-Formalien in `KONVENTIONEN.md` haben Vorrang.
