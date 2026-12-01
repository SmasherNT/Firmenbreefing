---
name: markt-wettbewerb
description: Recherchiert für ein Firmenbriefing Markt, Nachfrage und Programme, legt vor der Wettbewerbsrecherche einen Vergleichsplan fest, sammelt vergleichbare Wettbewerbsfakten und die regionale Präsenz des Zielunternehmens. Liefert nur Fakten als Teil für briefing-daten.json, ohne Scores oder Positionsurteile.
---

# Markt, Wettbewerb und regionale Präsenz

Vorher briefing-grundlagen laden; Suchwege in references/vergleich-und-praesenz.md.
Ergebnis ist ein Teil mit `quellen`, `claims` (M…), `inhalt.markt`, `phasen`.

## 1 Markt

- Größe, Wachstum, Treiber, Programme, Beschaffung, Regulierung im für den
  Auftrag relevanten Segment und in den relevanten Regionen.
- Je Kennzahl Definition, Region, Zeitraum, Einheit, Währung, Preisbasis.
- Daten von Behörden, Verbänden, Auftraggebern und Unternehmen bevorzugen.
  Keine Prognosen aus Snippets, keine ungelesenen kommerziellen Studien.
- Verteidigungsbudget ist kein Segmentvolumen, Rahmenhöchstwert kein Auftrag,
  Bestellung keine Lieferung, Zielkapazität kein Ist-Ausstoß.
- Fehlt ein Gesamtvolumen, belegte Programm- und Strukturdaten statt Schätzung.

## 2 Vergleichsplan zuerst

Bevor Wettbewerber recherchiert werden, festlegen und im Teil speichern:

1. **Vergleichseinheit:** konkrete Angebote derselben Systemklasse, also gleiche
   Aufgabe, gleiches Wirkprinzip und gleiche Leistungsklasse, nicht ganze
   Konzerne. Beispiel: Kanonen-Nahbereichsflugabwehr nicht mit
   Lenkflugkörpersystemen mittlerer Reichweite vergleichen. Varianten und
   Ausbaustufen unterscheiden. Jedes Kriterium muss für jede Zeile anwendbar sein.
2. **Drei bis fünf Wettbewerber** nach vergleichbarer Rolle, keine Rangliste.
3. **Drei bis fünf fachliche Kriterien**, bei Produktvergleichen überwiegend
   technisch, je mit Definition, Einheit und Bedingungen. Dazu immer
   „Belegter Einsatzstand“ und „Fertigungs- und Lieferfähigkeit“.

## 3 Wettbewerbsfakten

- Je Angebot und Kriterium die belegte Angabe mit Ursprung. „Bis zu“, Herstellerangabe,
  Medienangabe, Test und Einsatznachweis unterscheiden.
- Werte anderer Varianten nie übertragen. Radarreichweite ist keine
  Wirkungsreichweite. Geplante Integration ist kein Serienstand.
- Für das Zielunternehmen vorhandene P- und C-Claims per ID verwenden, nicht neu anlegen.
- Nichts gefunden: Zelle weglassen, sie erscheint als „nicht öffentlich belegt“.
- Passt ein Kriterium ausnahmsweise nicht: Zelle
  `{"nicht_anwendbar": true, "text": "Grund", "claims": [...]}`. Passen mehrere
  nicht, ist der Wettbewerber nicht vergleichbar: andere Zeile wählen.
- Keine Scores, keine Sieger, keine Summen.

## 4 Regionale Präsenz des Zielunternehmens

- Unternehmensweit, nicht nur im Fokusthema. Je Aktivität: Rechtsträger, Land und
  Ort, Funktion (Büro, Produktion, Integration, Service, Entwicklung, Partner,
  Kundenaktivität), Betreiber (eigen, partner, jv, kunde, ausland), Status
  (operativ oder angekündigt), Produktbezug.
- Eigene Infrastruktur nur mit Beleg als `eigen`. Partner-, JV- und Kundenanlagen
  nicht dem Zielunternehmen zurechnen. Kundenbelieferung belegt keinen Standort.
- Bei JV die Kontrolle getrennt belegen; Quote allein reicht nicht.
- Länder genau benennen: eine US-Präsenz belegt keine Präsenz in Kanada.
- Keine Stufen vergeben; das macht interpretation.

## 5 Mindestumfang

- Mindestens zwei Marktkennzahlen mit Definition, Region, Zeitraum und Quelle.
- Vergleich mit mindestens drei Zeilen (Zielunternehmen und zwei Wettbewerber)
  und mindestens drei Kriterien.
- Mindestens zwei Nachrichten- oder Fachmedien.
- Präsenz: `betreiber` genau einer von eigen, partner, jv, kunde, ausland;
  `status` genau einer von operativ, angekündigt. Details in den Text, nicht in
  diese Felder.
- Fehlt nach gezielter Suche etwas, Ausnahme mit Suchumfang statt Fülltext.

## 6 Vertiefungsrunde

Mit `stand` beginnen. Dann: Zellen ohne Beleg gezielt suchen; weitere
vergleichbare Wettbewerber derselben Systemklasse; Marktkennzahlen zu Budgets,
Programmen und Beschaffungen mit Definition; Präsenz je Region vervollständigen
(Produktion, Service, Integration, Partner, Lokalisierung) mit Rechtsträger und
Ort. Nur Neues und Geändertes, Zusammenführen mit `--ergaenzen`.

## 7 Teil schreiben

Die HTML zeigt daraus eine Capability Matrix und regionale Präsenzprofile.
Felder genau nach references/datenformat.md im Skill briefing-grundlagen:

- **Kriterien** mit `id`, `name`, `typ`, `frage`, `beleganforderung`, optional
  `bedingungen`:
  - `kennzahl` mit `einheit`; jede Zelle braucht eine Zahl in `wert` und einen
    Kurztext in `text`, z. B. „bis zu 150 °C (Herstellerangabe)“.
  - `evidenzstufe` mit `stufen` (z. B. 1 angekündigt … 4 Serie); jede Zelle
    bekommt die höchste belegte `stufe` nach dieser Definition, dazu `einordnung`
    (warum diese Stufe) und `grenze` (warum nicht höher).
  - `profil` mit Text in `text`.
- **Zeilen** mit `akteur`, `angebot`, beim Zielunternehmen `referenz: true`
  und `akteur` gleich `auftrag.kurzname`. Zellen ohne Beleg weglassen.
- **Präsenz** je Region `laender`, `schwerpunkt`, `produktbezug`, `abdeckung`,
  optional `fokus`; je Aktivität `akteur`, `land`, `ort`, `funktion`,
  `betreiber`, `status`, `statusdatum`, `produktbezug`, `beschreibung`,
  `eigentum`, `claims`; bei JV `kontrolle` und bei belegter Kontrolle `kontrollbeleg`.
- Alle sichtbaren Angaben sind A.
- Datei `teil-markt.json`, `phasen: {"markt": "fertig"}`, zusammenführen, validieren.
- Eigene Fokusthemen gehören in den Skill fokusthema, nicht hierher.
