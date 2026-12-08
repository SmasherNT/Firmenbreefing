---
name: durchgang-3-html
description: Durchgang 3 von 3 eines Vollbriefings – rendert aus einem freigegebenen Lauf (Durchgang 2) die HTML, prüft Ansicht/Links/Druck und schließt die Abnahme ab, ohne Zwischenstopp. Keine Recherche, keine neuen Bewertungen.
---

Lies CLAUDE.md, references/drei-durchgaenge.md, ausgabe-html-v2.md und den
briefing-output-Skill. Läuft ohne Rückfrage bis zum Endpunkt.
1. Lauf nach drei-durchgaenge.md bestimmen, ggf. Branch holen; `resume-run.py
   ... resume` ausführen. Ohne reusable final-review keine HTML: Grund nennen
   und auf Durchgang 2 verweisen.
2. briefing-output mit --full ausführen (render-briefing.py lokal, keine
   LLM-HTML). Renderfehler gezielt an zuständige Rolle; keine Prüfbarrieren
   umgehen. html-Checkpoint speichern.
3. Desktop-Ansicht, interne/Quellenlinks, Netzwerk/Filter/Details und Druck per
   Headless-Browser prüfen; nicht Ausführbares als offen führen.
4. output/abnahme.md abschließen (alle drei Durchgänge, tatsächliche Agenten,
   Reviews, Prüfungen, offene Grenzen), committen und pushen.
   Kurze Antwort mit HTML-Pfad und offenen Punkten.
