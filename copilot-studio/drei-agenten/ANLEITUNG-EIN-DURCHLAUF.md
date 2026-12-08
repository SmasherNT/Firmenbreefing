# Anleitung: Firmenbriefing mit drei Agenten, je ein Durchlauf

Gilt für das Paket `firmenbriefing-ein-durchlauf.zip`. Gleiche drei Agenten und
gleiche Skills wie die bisherige Fassung, aber ohne „weiter“-Runden: Jeder Agent
erledigt seinen Auftrag in **einer** Antwort.

| Durchlauf | Agent | Du schickst | Du bekommst |
|---|---|---|---|
| 1 | Firmenbriefing Recherche | den Auftrag | briefing-daten.xlsx |
| 2 | Firmenbriefing Prüfung | briefing-daten.xlsx + `prüfen` | briefing-daten-geprueft.xlsx |
| 3 | Firmenbriefing HTML | eine der beiden Excel-Dateien + `Erstelle die HTML` | briefing.html |

Die Prüfung ist weiterhin optional. Ohne Prüfung geht die Excel aus Durchlauf 1
direkt an den HTML-Agenten.

## Einrichten

### Agenten schon vorhanden (bisherige Fassung)

1. `firmenbriefing-ein-durchlauf.zip` entpacken. Die ZIP-Dateien unter `skills`
   **nicht** entpacken.
2. Agent „Firmenbriefing Recherche“ bearbeiten: Instructions vollständig durch
   `agenten/recherche/recherche-instructions.md` ersetzen, Gesprächsstarter
   aus `recherche-einstellungen.md` übernehmen. Skill `briefing-grundlagen.zip`
   neu hochladen (alte Version ersetzen).
3. Agent „Firmenbriefing Prüfung“ bearbeiten: Instructions durch
   `agenten/pruefung/pruefung-instructions.md` ersetzen, Gesprächsstarter aus
   `pruefung-einstellungen.md`. Skills `briefing-grundlagen.zip` und
   `pruefung-vertiefung.zip` neu hochladen.
4. Agent „Firmenbriefing HTML“ bleibt unverändert.
5. Speichern bzw. veröffentlichen.

Willst du beide Fassungen parallel behalten, lege die zwei Agenten stattdessen
neu an, z. B. als „Firmenbriefing Recherche 1x“ und „Firmenbriefing Prüfung 1x“.

### Neu einrichten

Wie in der bisherigen Anleitung (Teile 1 bis 5), nur mit den Instructions und
Einstellungen aus diesem Paket.

## Benutzen

1. **Recherche:** `Briefing zu [Firma], Fokus: [Thema], Gesprächspartner: [Name], [Position]`
   senden. Warten, bis briefing-daten.xlsx erscheint, und herunterladen. Kein
   „weiter“ nötig.
2. **Prüfung (optional):** briefing-daten.xlsx anhängen, `prüfen` oder
   `prüfen und vertiefe [Thema]` senden. briefing-daten-geprueft.xlsx herunterladen.
3. **HTML:** Excel anhängen, `Erstelle die HTML` senden, briefing.html herunterladen.

Je Modul macht die Recherche selbstständig die Grundrecherche und direkt danach
eine gezielte Vertiefung, ohne Pause. Eine Gesamtvertiefung über alle Module
entfällt; dafür ist die Prüfung mit `prüfen und vertiefe …` da.

## Falls eine Antwort abbricht

Copilot begrenzt Laufzeit und Länge einer Antwort. Bricht eine Antwort ohne
Datei ab, im selben Chat `fortsetzen` schreiben. Der Agent arbeitet ab dem ersten
nicht fertigen Modul bzw. Kapitel weiter; er hat den Zwischenstand nach jedem
Modul still gespeichert. In einem neuen Chat zuerst die letzte Excel-Datei
anhängen, dann `fortsetzen`. Passiert das bei Vollbriefings regelmäßig, ist die
bisherige Fassung mit „weiter“-Runden die sicherere Wahl.

## Häufige Probleme

| Problem | Lösung |
|---|---|
| Agent fragt trotzdem nach „weiter“ | Prüfen, ob die neuen Instructions vollständig eingefügt und die neuen Skill-ZIPs hochgeladen sind. |
| Antwort endet ohne Datei | `fortsetzen` schreiben (siehe oben). |
| Nach Vertiefung fehlen Angebote | Dem Agenten schreiben: `Führe Vertiefungsteile nur mit --ergaenzen zusammen.` |
| HTML-Agent meldet Fehler | Die Fehler zeigen, welcher Agent nacharbeiten muss; Datei dort hochladen und die Fehler nennen. |
| Datei nach einiger Zeit weg | Dateien immer sofort herunterladen. |
