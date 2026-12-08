---
name: durchgang-2-pruefung
description: Durchgang 2 von 3 eines Vollbriefings – Basis-Review, Positionierung, SWOT und Schluss-Review eines vorhandenen Laufs aus Durchgang 1, ohne Zwischenstopp. Keine neue allgemeine Recherche, keine HTML.
---

Lies CLAUDE.md, references/drei-durchgaenge.md, parallele-quellenpruefung.md,
pruefauftraege.md und interpretationsphase.md. Läuft ohne Rückfrage bis zum Endpunkt.
1. Lauf nach drei-durchgaenge.md bestimmen, ggf. Branch holen; `resume-run.py
   ... resume` ausführen. Nur reusable übernehmen; ist facts nicht reusable,
   offene Fakten zuerst gezielt nachholen bzw. Quellen erneut abrufen.
2. Basis-Review wie facts-briefing Schritt 6: review-work.py prepare,
   review-shards.py split, alle Dokumentjobs parallel an source-document-reviewer,
   collect, source-reviewer als Leitprüfer, merge, stamp-review.py --work.
   Wesentliche Korrekturen an zuständige Faktenrolle, betroffene Claims erneut
   prüfen (max. zwei Runden). basis-review-Checkpoint speichern.
3. Interpretation wie company-briefing Schritt 4 und interpretation-briefing
   Schritte 2–5: positioning-analyst mit --portfolio, --module-insights, --presence,
   danach swot-analyst; mechanische Prüfungen, Checkpoints.
4. Schluss-Review wie interpretation-briefing Schritte 6–7; final-review-Checkpoint
   erst nach Freigabe. Bei Materialfehlern nach zwei Runden blockieren.
5. output/abnahme.md (Durchgang 2) fortschreiben, committen und pushen.
   Kurze Antwort: Freigabestatus, offene Punkte und der nächste Aufruf
   `/durchgang-3-html runs/<run_id>` mit Branchname.
