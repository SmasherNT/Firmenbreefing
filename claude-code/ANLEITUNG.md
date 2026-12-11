# Schritt-für-Schritt-Anleitung: Firmenbriefing in Claude Code

Gilt für das Paket `firmenbriefing-claude-code.zip`. Der Ordner enthält alles,
was Claude Code braucht. GitHub ist nicht nötig.

## So arbeitet das System

Du schreibst einen Auftrag. Der Hauptagent legt einen Lauf an und startet
nacheinander eigene Agenten für Recherche, Prüfung und Bewertung. Am Ende
erzeugt ein Skript die HTML. Aufbau: `architektur.png`.

| Schritt | Wer | Ergebnis |
|---|---|---|
| 1 Fakten | 4 Recherche-Agenten parallel, dazu je Fokusthema ein eigener | Faktenpaket mit Quellen |
| 2 Basis-Review | bis zu 3 Dokumentprüfer, dann Leitprüfer | review-basis.md |
| 3 Interpretation | Positionierung, danach SWOT | Summary, Matrix, Reife, Präsenz, SWOT |
| 4 Schluss-Review | Leitprüfer (Dokumentprüfer nur für neue Quellen) | review-final.md |
| 5 HTML | Skript, kein Modell | briefing.html, abnahme.md |

## Teil 1: Voraussetzungen (einmalig)

1. **Claude Code** in der Claude-Desktop-App (Bereich „Code“) oder als
   Terminalprogramm `claude`. Ein normaler Claude-Chat oder Cowork reicht nicht:
   Nur Claude Code lädt die Agenten aus `.claude/agents` als eigene Agenten.
2. **Zugang zu Opus 5.5 und Sonnet 5.5** im Claude-Konto. Die Agenten sind fest
   auf diese Modelle eingestellt (siehe Grafik).
3. **Python 3** auf dem Rechner, ohne Zusatzpakete. Die Skripte für Prüfung und
   HTML laufen damit. Prüfen: `python3 --version`.
   **Mac und Linux** laufen direkt. **Windows nur über WSL** (Windows-Subsystem
   für Linux): Das Skript für Checkpoints und Wiederaufnahme (`resume-run.py`)
   nutzt eine Dateisperre, die es unter Windows nicht gibt, und bricht dort ab.
4. Optional **Node.js mit Playwright/Chromium** für die automatische Browserprüfung
   der HTML. Ohne steht diese Prüfung in der Abnahme als „nicht geprüft“; die HTML
   entsteht trotzdem.

## Teil 2: Ordner einrichten (2 Minuten)

5. `firmenbriefing-claude-code.zip` entpacken. Es entsteht der Ordner
   `firmenbriefing-claude-code`.
6. Prüfen, dass der versteckte Ordner `.claude` mit entpackt wurde
   (Mac: im Finder Cmd+Shift+Punkt; Windows: Explorer → Ansicht → Ausgeblendete
   Elemente). Fehlt er, kennt Claude weder Agenten noch Skills.
7. Optional einmal testen, dass alles vollständig ist, im Ordner:
   `python3 -m unittest discover -s tests -p 'test_*.py'` → am Ende „OK“.

## Teil 3: Claude Code öffnen

8. **Desktop-App:** Bereich „Code“ öffnen, „Ordner öffnen“ bzw. Projekt wählen und
   genau den Ordner `firmenbriefing-claude-code` angeben.
   **Terminal:** in den Ordner wechseln und `claude` starten.
9. Berechtigungsmodus wählen. Damit der Lauf ohne ständiges Bestätigen durchläuft:
   „Auto“ bzw. „Bearbeitungen automatisch annehmen“. Sonst fragt Claude bei
   Websuche, Webabrufen und Skripten jeweils nach.

## Teil 4: Briefing starten

10. Auftrag schreiben, zum Beispiel:

    ```
    Erstelle ein vollständiges HTML-Briefing zu Rheinmetall. Fokusthema: Luftabwehr. Gesprächspartner: Armin Papperger, Vorstandsvorsitzender (CEO).
    ```

    Ohne Fokusthema entsteht ein allgemeines Firmenbriefing, ohne Gesprächspartner
    entfällt die Personenseite. Mehrere Fokusthemen mit Komma trennen; jedes bekommt
    eine eigene Seite.
11. Warten. Ein Vollbriefing dauert lange und startet viele Agenten. Claude fragt
    nur zurück, wenn die Firma nicht eindeutig ist.
12. Ergebnis im Ordner `runs/<Lauf>/output/`:
    - `briefing.html` im Browser öffnen (funktioniert offline, auch Drucken/PDF),
    - `abnahme.md`: welche Agenten liefen, Prüfergebnisse, offene Punkte.

## Weitere Aufträge

| Du schreibst | Es passiert |
|---|---|
| `Nur Faktenbasis zu [Firma]` | nur Schritt 1 und 2, keine HTML |
| `Interpretiere den Lauf runs/<Lauf>` | nur Schritt 3 und 4 auf vorhandenen Fakten |
| `Nur Portfolio zu [Firma]` | Einzelmodul-Test, schneller |
| `weiter` / `Setze den Lauf runs/<Lauf> fort` | nach einer Unterbrechung ab dem letzten geprüften Schritt |

## Häufige Probleme

| Problem | Lösung |
|---|---|
| Lauf bricht wegen Nutzungslimit ab | Später `Setze den Lauf runs/<Lauf> fort` schreiben. Fertige, geprüfte Schritte werden übernommen. |
| Quellen älter als 24 Stunden beim Fortsetzen | Werden automatisch neu abgerufen; Fortsetzen möglichst am selben oder nächsten Tag. |
| Claude kennt die Agenten nicht | Ordner `.claude` fehlt oder falscher Ordner geöffnet. Genau den Ordner mit `CLAUDE.md` öffnen. |
| „python3 nicht gefunden“ | Python 3 installieren. |
| Fehler „No module named fcntl“ | Windows ohne WSL; Ordner in WSL öffnen und Claude Code dort starten. |
| Modell nicht verfügbar | Konto braucht Zugang zu Opus 5.5 und Sonnet 5.5; mit `/model` prüfen. |
| Keine finale HTML, Lauf „blockiert“ | Gewollt: Nach zwei erfolglosen Korrekturrunden gibt das System keine fehlerhafte HTML aus. Gründe stehen in `abnahme.md`. |
| Viele Bestätigungsfragen | Berechtigungsmodus auf „Auto“ stellen (Teil 3, Schritt 9). |

## Was im Ordner liegt

| Pfad | Inhalt |
|---|---|
| CLAUDE.md | Hauptregeln, die Claude Code automatisch liest |
| .claude/agents/ | 10 Agenten mit fester Modellwahl |
| .claude/skills/ | 12 Abläufe (z. B. company-briefing, briefing-output) |
| .claude/settings.json | Modell des Hauptagenten |
| references/ | Fachregeln, Datenformate, HTML-Vorlagen |
| scripts/ | Python-Skripte für Prüfpaket, Review, Checkpoints, HTML |
| tests/ | automatische Tests |
| examples/ | Beispiel-HTML zum Ansehen |
| runs/ | entsteht beim ersten Lauf, ein Ordner je Briefing |
