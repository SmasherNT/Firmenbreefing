# Firmenbriefing für Claude Code: Paket

Eigenständiger Ordner zum Ausführen des Firmenbriefing-Systems in Claude Code,
ohne GitHub. Ordner öffnen, Auftrag schreiben, fertig.

| Datei | Inhalt |
|---|---|
| ANLEITUNG.md | Einrichtung und Benutzung Schritt für Schritt |
| architektur.png / architektur.html | Grafik: Aufbau der Agenten, Modelle, Ablauf |
| tools/build.py | baut dist/firmenbriefing-claude-code.zip aus dem aktuellen Projektstand |
| dist/firmenbriefing-claude-code.zip | fertiges Paket zum Weitergeben |

Das ZIP enthält das Projekt (CLAUDE.md, .claude/, references/, scripts/, tests/,
examples/, input/, output/, work/) plus ANLEITUNG.md und die Grafik. Nicht
enthalten: frühere Läufe (runs/) und die Copilot-Fassungen (copilot-studio/,
copilot-cowork/), weil Claude Code sie nicht braucht.

Stand: neuester Projektstand mit eigenen Fokusseiten je Thema. Die automatischen
Tests laufen durch; ein vollständiger echter Lauf mit genau diesem Stand steht noch
aus. Letzter vollständig bestandener Lauf: Branch claude/sleepy-ride-siq2n8
(Rheinmetall, 19./20.10.2026), älterer Stand ohne Fokusseiten.

## Pflege

```bash
python3 claude-code/tools/build.py
```

Danach `dist/firmenbriefing-claude-code.zip` weitergeben. Grafik nach Änderungen an
architektur.html neu als architektur.png speichern (z. B. Browser-Screenshot, 1500 px).
