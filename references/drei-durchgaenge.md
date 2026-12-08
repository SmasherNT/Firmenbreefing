# Vollbriefing in drei Durchgängen

Gleicher fachlicher Ablauf wie company-briefing, aufgeteilt in drei Starts.
Rollen, Modelle, Prüftiefe, Reviews und Freigabebarrieren bleiben unverändert.
Neu ist nur die Einteilung und dass jeder Durchgang ohne Zwischenstopp bis zu
seinem festen Endpunkt läuft. Die Reihenfolge wird über resume-run.py gesichert.

| Durchgang | Skill | Checkpoint-Stufen | Endpunkt |
|---|---|---|---|
| 1 Recherche | durchgang-1-recherche | context, portfolio, plan, cluster, market, focus:<id>, facts | review-packet.json + facts-Checkpoint |
| 2 Prüfung | durchgang-2-pruefung | basis-review, positioning, swot, final-review | review-final.md freigegeben + Checkpoint |
| 3 HTML | durchgang-3-html | html | Firmenbriefing.html + output/abnahme.md |

Positionierung und SWOT liegen in Durchgang 2, weil sie nur auf ein freigegebenes
Basis-Review aufsetzen dürfen; Durchgang 2 ist damit Basis-Review → Ableitungen →
Schluss-Review in einem Start.

## Ohne „weiter“ durchlaufen

- Innerhalb eines Durchgangs keine Rückfrage, kein „Soll ich fortfahren?“, keine
  Statusmeldung als Antwortende. Nach jeder Agentenrückgabe sofort den nächsten
  Schritt ausführen, bis der Endpunkt erreicht oder ein echter Blocker da ist.
- Unabhängige Agenten (Faktenrollen, Fokusagenten, Dokumentprüfer) in einer
  Nachricht gemeinsam starten. Wenn der nächste Schritt vom Ergebnis abhängt,
  Agenten im Vordergrund starten (run_in_background: false), sonst auf die
  Abschlussmeldung warten statt den Zug mit einer Frage zu beenden.
- Zustand nur aus Dateien lesen: Auftrag, Manifest, checkpoints.json, Arbeitsdateien.
  Keine langen Agentenrückgaben in den Hauptkontext übernehmen; Rückgaben kurz.
- Korrekturrunden (höchstens zwei) gehören in den Durchgang, in dem der Fehler
  auftritt; neue Fakten in Durchgang 2 gezielt an die zuständige Faktenrolle,
  danach betroffene Claims erneut prüfen.
- Echte Blocker: blockierende Mehrdeutigkeit im Auftrag (nur Durchgang 1, vor dem
  Start), Materialfehler nach zwei Korrekturrunden, fehlende Vorstufe, Werkzeug-
  oder Zugriffsausfall. Dann stoppen, Grund und offenen Schritt in abnahme.md und
  der Antwort nennen; nichts als freigegeben markieren.

## Lauf zwischen den Durchgängen finden

Durchgang 2 und 3 setzen genau den Lauf fort, den die Nachricht nennt (run_id oder
Pfad). Nennt sie keinen, nur dann den Lauf nehmen, wenn unter runs/ genau ein Lauf
existiert, dessen resume den passenden next_stage meldet (basis-review bzw. html);
sonst kurz nach der run_id fragen. Das ist Fortsetzung desselben Auftrags, kein
Reuse zwischen Läufen nach lauf-wiederaufnahme.md.

Am Ende von Durchgang 1 und 2 Laufdateien committen und in den Arbeitsbranch pushen
und in der Antwort den fertigen Aufruf für den nächsten Durchgang samt run_id und
Branch nennen. Der Dokumentcache (runs/*/work/document-cache/) ist gitignoriert und
wird nicht gepusht (Quellkopien Dritter, öffentliches Repository).

Standard: alle drei Durchgänge in derselben Sitzung nacheinander starten; der Cache
bleibt dann erhalten. In einer neuen Sitzung zuerst den Branch des Vordurchgangs
holen (`git fetch origin <branch>` und `git checkout FETCH_HEAD -- runs/<run_id>`),
dann resume. Fehlende oder über 24 Stunden alte Quellaufnahmen nach
lauf-wiederaufnahme.md erneut tatsächlich abrufen (HTTP per source-cache.py fetch
--refresh, Tool-/Browserquellen durch die zuständige Rolle) – im selben Durchgang.
Alle drei Durchgänge möglichst innerhalb von 24 Stunden ausführen.

## Abnahme

output/abnahme.md wird in jedem Durchgang fortgeschrieben: Durchgang, ausgeführte
Agenten, Checkpoints, Korrekturen, offene Punkte. Durchgang 3 ergänzt Render-,
Browser- und Druckprüfung. Cache, Fingerprints und mechanische Pässe bleiben
keine Inhaltsfreigabe.
