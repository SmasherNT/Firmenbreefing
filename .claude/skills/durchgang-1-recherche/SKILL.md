---
name: durchgang-1-recherche
description: Durchgang 1 von 3 eines Vollbriefings – startet einen neuen Lauf und erledigt die komplette Faktenrecherche (Kontext, Portfolio, Cluster, Markt, Fokusthemen) bis zum Faktenpaket, ohne Zwischenstopp. Nur bei tatsächlichem Firmenauftrag, nicht bei Einrichtung oder Systemfragen.
---

Lies CLAUDE.md, references/drei-durchgaenge.md, defaults.md, ausgabe-html-v2.md
und faktenphase.md. Läuft ohne Rückfrage bis zum Endpunkt durch.
1. Wie company-briefing Schritt 1: Firma, Themen in Nutzerreihenfolge, optionale
   berufliche Person aus der Nachricht; Defaults ergänzen, nur blockierende
   Mehrdeutigkeit vor dem Start klären. Neuer Lauf runs/<run_id>/ mit
   input/auftrag.md und facts-run.json (topics, focus_pages, person).
   Dokumentcache nach recherche-wiederverwendung.md initialisieren und Checkpoints
   einmal mit `resume-run.py ... init ... --full` anlegen.
2. Wie company-briefing Schritt 2 und facts-briefing Schritte 2–5: context,
   portfolio, cluster parallel delegieren, je focus_pages-Eintrag einen eigenen
   focus-analyst (Sonnet 5.5 Medium) im selben Start; Vergleichsplan festlegen,
   dann market-facts-analyst. Nach jeder fertigen Rolle Checkpoint speichern,
   facts-index.json bei Bedarf erneuern.
3. prepare-facts.py mit allen Kern- und Fokusmodulen (und Plan) ausführen; formale
   Fehler gezielt an die zuständige Rolle, höchstens zwei Korrekturrunden.
   facts-Checkpoint speichern. Kein Review, keine Interpretation, keine HTML.
4. output/abnahme.md (Durchgang 1) schreiben, Laufdateien committen und pushen.
   Kurze Antwort: Faktenstatus je Rolle, offene Punkte und der nächste Aufruf
   `/durchgang-2-pruefung runs/<run_id>` mit Branchname.
