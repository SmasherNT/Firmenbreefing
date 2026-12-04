#!/usr/bin/env python3
"""Fuehrt die Agenten-JSONs zusammen, prueft Konsistenz und erzeugt Excel + HTML.

Aufruf: python3 build.py
Eingabe: work/*.json (Schema siehe work/SPEZIFIKATION.md)
Ausgabe: output/luftverteidigung-bestellungen.xlsx, output/luftverteidigung-bestellungen.html,
         output/pruefbericht.md
"""
import html
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

BASE = Path(__file__).resolve().parent
WORK = BASE / "work"
OUT = BASE / "output"
OUT.mkdir(exist_ok=True)

SYSTEM_ORDER = [
    "IRIS-T SLM", "IRIS-T SLS", "IRIS-T SLM Naval", "IRIS-T SLX",
    "SAMP/T", "SAMP/T NG",
    "HİSAR-A", "HİSAR-A+", "HİSAR-O", "HİSAR-O+", "SİPER",
    "NASAMS", "NOMADS", "EMADS", "Patriot",
]
STUFE_TEXT = {
    1: "Staatliche Primärquelle",
    2: "Hersteller-Primärquelle",
    3: "Mehrere unabhängige seriöse Quellen",
    4: "Eine seriöse Medien-/Fachquelle",
    5: "Sekundär / schwach / nicht geöffnet",
    6: "Indiz ohne Vertragsbeleg",
}
STUFE_FARBE = {1: "0E3D7E", 2: "1757AC", 3: "2370CD", 4: "338CED", 5: "6AABF1", 6: "84B9F3"}
STUFE_TEXTFARBE = {1: "FFFFFF", 2: "FFFFFF", 3: "FFFFFF", 4: "FFFFFF", 5: "0B0B0B", 6: "0B0B0B"}
VERTRAG_STATUS = {"Vertrag unterzeichnet", "In Lieferung", "Vollständig geliefert"}


def norm_status(s):
    s = (s or "").strip()
    low = s.lower()
    if "storn" in low or "abgesagt" in low:
        return "Storniert"
    if "vollständig" in low or "vollstaendig" in low:
        return "Vollständig geliefert"
    if "lieferung" in low:
        return "In Lieferung"
    if "vertrag" in low:
        return "Vertrag unterzeichnet"
    if "genehm" in low:
        return "Staatliche Genehmigung"
    if "absicht" in low or "auswahl" in low:
        return "Absicht/Auswahl"
    return s or "unklar"


def domain(url):
    try:
        d = urlparse(url).netloc.lower()
        return d[4:] if d.startswith("www.") else d
    except Exception:
        return ""


KONS = json.loads((BASE / "konsolidierung.json").read_text(encoding="utf-8")).get("summen_korrekturen", {}) \
    if (BASE / "konsolidierung.json").exists() else {}


def load():
    eintraege, quellen, luecken, agents = [], {}, [], []
    for f in sorted(WORK.glob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        agent = data.get("agent", f.stem)
        agents.append((agent, f.name, len(data.get("eintraege", [])), len(data.get("quellen", []))))
        for q in data.get("quellen", []):
            q = dict(q)
            q["_agent"] = agent
            if q["qid"] in quellen:
                raise SystemExit(f"Doppelte qid {q['qid']} in {f.name}")
            quellen[q["qid"]] = q
        for e in data.get("eintraege", []):
            e = dict(e)
            e["_agent"] = agent
            eintraege.append(e)
        for l in data.get("luecken", []):
            luecken.append((agent, l))
    return eintraege, quellen, luecken, agents


def berechne_stufe(qids, quellen):
    """Beste Stufe aus Einzelquellen; >=2 unabhaengige Medien/Forschung (versch. Domains) -> 3."""
    qs = [quellen[q] for q in qids if q in quellen]
    if not qs:
        return None
    stufen = []
    medien_domains = set()
    for q in qs:
        s = q.get("stufe_einzeln") or 5
        if q.get("geoeffnet") is False:
            s = max(s, 5)
        stufen.append(s)
        if q.get("geoeffnet") is not False and q.get("quellentyp") in ("medien", "forschung") and s <= 4:
            medien_domains.add(domain(q.get("url", "")) or q.get("herausgeber", ""))
    best = min(stufen)
    if len(medien_domains) >= 2:
        best = min(best, 3)
    return best


def pruefe(eintraege, quellen):
    probleme = []
    ids = set()
    for e in eintraege:
        eid = e.get("id")
        if eid in ids:
            probleme.append(f"{eid}: doppelte ID")
        ids.add(eid)
        e["status_norm"] = norm_status(e.get("status"))
        alle_q = list(e.get("quellen_bestellung") or []) + list(e.get("quellen_plan") or [])
        for l in e.get("lieferungen") or []:
            alle_q += l.get("quellen") or []
        fehlend = [q for q in alle_q if q not in quellen]
        if fehlend:
            probleme.append(f"{eid}: unbekannte Quellen {fehlend}")
        e["_alle_quellen"] = list(dict.fromkeys(q for q in alle_q if q in quellen))
        e["stufe_bestellung_berechnet"] = berechne_stufe(e.get("quellen_bestellung") or [], quellen)
        lq = [q for l in (e.get("lieferungen") or []) for q in (l.get("quellen") or [])]
        e["stufe_lieferung_berechnet"] = berechne_stufe(lq, quellen) if lq else None
        angabe = e.get("vertrauen_bestellung")
        ber = e["stufe_bestellung_berechnet"]
        if angabe is not None and ber is not None and angabe < ber:
            probleme.append(
                f"{eid}: Agent-Stufe Bestellung {angabe} besser als aus Quellen ableitbar ({ber}) – berechnete Stufe verwendet")
        e["stufe_bestellung"] = max(x for x in (angabe, ber) if x is not None) if (angabe or ber) else None
        angl = e.get("vertrauen_lieferung")
        berl = e["stufe_lieferung_berechnet"]
        e["stufe_lieferung"] = max(x for x in (angl, berl) if x is not None) if (angl or berl) else None
        if not (e.get("quellen_bestellung")):
            probleme.append(f"{eid}: keine Quelle für die Bestellung")
    for qid, q in quellen.items():
        if not q.get("url"):
            probleme.append(f"{qid}: Quelle ohne URL")
    return probleme


def in_summe(e):
    k = KONS.get(e.get("id"), {})
    if e["status_norm"] not in VERTRAG_STATUS:
        return "nein (kein Vertrag)"
    if not k.get("summe", True):
        return "nein (Doppelung)"
    if "fk_summe" in k:
        return f"teilweise ({k['fk_summe']})"
    return "ja"


def sys_key(s):
    return (SYSTEM_ORDER.index(s) if s in SYSTEM_ORDER else 99, s)


def jahressummen(eintraege):
    best = defaultdict(lambda: defaultdict(lambda: {"fe": 0, "fk": 0, "vertraege": 0}))
    gel = defaultdict(lambda: defaultdict(lambda: {"fe": 0, "fk": 0, "sonst": 0}))
    for e in eintraege:
        s = e.get("system", "?")
        k = KONS.get(e.get("id"), {})
        if e["status_norm"] in VERTRAG_STATUS and e.get("bestellt_jahr") and k.get("summe", True):
            c = best[s][e["bestellt_jahr"]]
            c["vertraege"] += 1
            if e.get("bestelltyp") == "System" and e.get("feuereinheiten_normalisiert"):
                c["fe"] += e["feuereinheiten_normalisiert"]
            if (e.get("bestellt_einheit") or "").lower().startswith("flugk") and e.get("bestellt_menge"):
                c["fk"] += k.get("fk_summe", e["bestellt_menge"])
        for l in e.get("lieferungen") or []:
            if not l.get("jahr") or l.get("menge") is None:
                continue
            einheit = (l.get("einheit") or "").lower()
            if "bestand" in einheit or "kumul" in einheit:
                continue  # Bestandsangabe, keine Jahreslieferung
            c = gel[s][l["jahr"]]
            if einheit.startswith("flugk"):
                c["fk"] += l["menge"]
            elif einheit.startswith(("feuer", "batter", "system")):
                c["fe"] += l["menge"]
            else:
                c["sonst"] += l["menge"]
    return best, gel


# ---------------------------------------------------------------- Excel
HEAD_FILL = PatternFill("solid", fgColor="1F3A5F")
HEAD_FONT = Font(color="FFFFFF", bold=True)


def sheet(wb, title, header, rows, widths=None, table=True):
    ws = wb.create_sheet(title)
    ws.append(header)
    for r in rows:
        ws.append(r)
    for c in ws[1]:
        c.fill, c.font = HEAD_FILL, HEAD_FONT
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    for i, h in enumerate(header, 1):
        w = (widths or {}).get(h, min(max(12, len(str(h)) + 2), 40))
        ws.column_dimensions[get_column_letter(i)].width = w
    if table and rows:
        ref = f"A1:{get_column_letter(len(header))}{len(rows) + 1}"
        name = re.sub(r"[^A-Za-z]", "", title)[:20] or "T"
        t = Table(displayName=name, ref=ref)
        t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        ws.add_table(t)
    return ws


def faerbe_stufen(ws, spalten):
    head = [c.value for c in ws[1]]
    for name in spalten:
        if name not in head:
            continue
        col = head.index(name) + 1
        for row in ws.iter_rows(min_row=2, min_col=col, max_col=col):
            c = row[0]
            if isinstance(c.value, int) and c.value in STUFE_FARBE:
                c.fill = PatternFill("solid", fgColor=STUFE_FARBE[c.value])
                c.font = Font(color=STUFE_TEXTFARBE[c.value], bold=True)
                c.alignment = Alignment(horizontal="center")


def j(x):
    return "" if x is None else x


def build_excel(eintraege, quellen, luecken, agents, probleme, best, gel):
    wb = Workbook()
    ws = wb.active
    ws.title = "Legende"
    ws.append(["Datenbank Bestellungen & Lieferungen bodengebundener Luftverteidigung"])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append(["Recherchestand", "2026-12-03"])
    ws.append(["Datensätze", len(eintraege)])
    ws.append(["Quellen", len(quellen)])
    ws.append(["Staatliche Quellen", sum(1 for q in quellen.values() if q.get("quellentyp") == "staatlich")])
    ws.append([])
    ws.append(["Vertrauensstufe", "Bedeutung"])
    for k, v in STUFE_TEXT.items():
        ws.append([k, v])
        ws.cell(ws.max_row, 1).fill = PatternFill("solid", fgColor=STUFE_FARBE[k])
        ws.cell(ws.max_row, 1).font = Font(color=STUFE_TEXTFARBE[k], bold=True)
    ws.append([])
    for t in [
        "Stufe je Aussage = beste Stufe der zugehörigen Quellen; ≥2 unabhängige Medien/Forschung (verschiedene Domains) ergeben Stufe 3.",
        "Stufe wird nie besser angezeigt, als die gelisteten Quellen tragen (Agentenangabe und Berechnung, der schlechtere Wert gilt).",
        "Nicht geöffnete Quellen zählen höchstens als Stufe 5.",
        "Ukraine: nur Empfängerland, nur Neubestellungen/Neuproduktion. Abgaben aus Beständen von Streitkräften sind NICHT enthalten.",
        "SAMP/T: Spalte 'SAMP/T alte Version' = ja kennzeichnet SAMP/T (Mamba/Block 1), nein = SAMP/T NG.",
        "Lieferangaben mit Einheit (Bestand) sind Bestandsangaben und zählen nicht als Jahreslieferung. Jahressummen zählen nur unterzeichnete Verträge (Status Vertrag / In Lieferung / Vollständig geliefert); Absichten und Genehmigungen (z. B. DSCA) nicht.",
        "Feuereinheiten normalisiert nur, wo die Quelle das hergibt; leere Felder = nicht belegt, nicht null.",
        "Feuereinheit ist je System/Land unterschiedlich definiert (z. B. Polen: Batterie = 2 FE; Patriot meist 1 Radar + 1 Feuerleitstand = 1 FE). Herleitung je Zeile in 'Normalisierung'.",
        "Doppelungen (gleicher Kauf in mehreren Vertragsstufen) bleiben als Zeilen erhalten, zählen aber nur einmal in den Jahressummen (Spalte 'In Jahressumme').",
        "Gebrauchtkäufe zwischen Staaten (z. B. Spanien ex Bundeswehr) sind enthalten und in der Version gekennzeichnet.",
    ]:
        ws.append([t])
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 60

    rows = []
    for e in sorted(eintraege, key=lambda e: (sys_key(e.get("system", "")), e.get("kaeuferland", ""), e.get("bestellt_jahr") or 0)):
        lief = "; ".join(
            f"{l.get('jahr')}: {j(l.get('menge'))} {j(l.get('einheit'))}".strip() for l in (e.get("lieferungen") or []))
        geliefert_summe = sum(l.get("menge") or 0 for l in (e.get("lieferungen") or []))
        samp = e.get("samp_t_alte_version")
        rows.append([
            e.get("id"), e.get("system"), e.get("version"),
            "" if samp is None else ("ja" if samp else "nein"),
            e.get("hersteller"), e.get("kaeuferland"), e.get("nutzer"), e.get("bestelltyp"),
            e["status_norm"], j(e.get("bestellt_jahr")), e.get("bestellt_datum"),
            j(e.get("bestellt_menge")), e.get("bestellt_einheit"), e.get("bestellt_menge_text"),
            j(e.get("feuereinheiten_normalisiert")), e.get("normalisierung_hinweis"), e.get("vertragswert_text") or (
                f"{e.get('vertragswert')} {e.get('waehrung')}" if e.get("vertragswert") else ""),
            lief, geliefert_summe or "", e.get("geplante_lieferung"),
            j(e.get("stufe_bestellung")), j(e.get("stufe_lieferung")),
            len(e["_alle_quellen"]),
            sum(1 for q in e["_alle_quellen"] if quellen[q].get("quellentyp") == "staatlich"),
            ", ".join(e.get("quellen_bestellung") or []),
            ", ".join(dict.fromkeys(q for l in (e.get("lieferungen") or []) for q in (l.get("quellen") or []))),
            e.get("widersprueche"), e.get("bemerkung"),
            in_summe(e), KONS.get(e.get("id"), {}).get("grund", ""),
        ])
    header = ["ID", "System", "Version", "SAMP/T alte Version", "Hersteller", "Käuferland", "Nutzer",
              "Bestelltyp", "Status", "Bestellt Jahr", "Bestellt Datum", "Bestellt Menge", "Einheit",
              "Menge (Originaltext)", "Feuereinheiten normalisiert", "Normalisierung", "Vertragswert", "Erhalten (Jahr: Menge)",
              "Erhalten Summe", "Geplante Lieferung", "Vertrauen Bestellung", "Vertrauen Lieferung",
              "Anzahl Quellen", "davon staatlich", "Quellen Bestellung", "Quellen Lieferung",
              "Widersprüche", "Bemerkung", "In Jahressumme", "Konsolidierungshinweis"]
    ws = sheet(wb, "Bestellungen", header, rows,
               {"Version": 22, "Menge (Originaltext)": 40, "Erhalten (Jahr: Menge)": 34, "Bemerkung": 60,
                "Widersprüche": 40, "Quellen Bestellung": 30, "Quellen Lieferung": 30, "Käuferland": 16})
    faerbe_stufen(ws, ["Vertrauen Bestellung", "Vertrauen Lieferung"])

    lrows = []
    for e in eintraege:
        for l in e.get("lieferungen") or []:
            lrows.append([e.get("id"), e.get("system"), e.get("version"), e.get("kaeuferland"), j(l.get("jahr")),
                          j(l.get("menge")), l.get("einheit"), l.get("text"),
                          j(l.get("vertrauen") or berechne_stufe(l.get("quellen") or [], quellen)),
                          ", ".join(l.get("quellen") or [])])
    lrows.sort(key=lambda r: (sys_key(r[1] or ""), r[3] or "", r[4] or 0))
    ws = sheet(wb, "Lieferungen", ["ID", "System", "Version", "Käuferland", "Jahr", "Menge", "Einheit",
                                    "Originaltext", "Vertrauen", "Quellen"], lrows, {"Originaltext": 50})
    faerbe_stufen(ws, ["Vertrauen"])

    jahre = sorted({y for d in (best, gel) for s in d.values() for y in s})
    systeme = sorted({s for d in (best, gel) for s in d}, key=sys_key)
    for titel, d, key in [("Jahr Bestellt FE", best, "fe"), ("Jahr Bestellt Vertraege", best, "vertraege"),
                          ("Jahr Bestellt Flugkoerper", best, "fk"), ("Jahr Geliefert FE", gel, "fe"),
                          ("Jahr Geliefert Flugkoerper", gel, "fk")]:
        rows = []
        for s in systeme:
            vals = [d[s][y][key] if y in d[s] and d[s][y][key] else "" for y in jahre]
            rows.append([s] + vals + [sum(v for v in vals if v != "")])
        sheet(wb, titel, ["System"] + [str(y) for y in jahre] + ["Summe"], rows,
              {"System": 18}, table=False)

    qrows = []
    for qid, q in sorted(quellen.items(), key=lambda kv: (kv[1].get("stufe_einzeln") or 9, kv[0])):
        qrows.append([qid, q.get("stufe_einzeln"), q.get("quellentyp"), q.get("herausgeber"), q.get("titel"),
                      q.get("datum"), q.get("abgerufen"), "ja" if q.get("geoeffnet") else "nein",
                      q.get("sprache"), q.get("url"), q.get("belegstelle"), q["_agent"]])
    ws = sheet(wb, "Quellen", ["QID", "Stufe", "Typ", "Herausgeber", "Titel", "Datum", "Abgerufen",
                               "Geöffnet", "Sprache", "URL", "Belegstelle", "Rechercheblock"], qrows,
               {"Titel": 45, "URL": 50, "Belegstelle": 70, "Herausgeber": 24})
    faerbe_stufen(ws, ["Stufe"])
    head = [c.value for c in ws[1]]
    ucol = head.index("URL") + 1
    for row in ws.iter_rows(min_row=2, min_col=ucol, max_col=ucol):
        c = row[0]
        if c.value and str(c.value).startswith("http"):
            c.hyperlink = c.value
            c.font = Font(color="1F5FBF", underline="single")

    sheet(wb, "Luecken", ["Rechercheblock", "Lücke / offene Frage"], [[a, l] for a, l in luecken],
          {"Lücke / offene Frage": 110})
    sheet(wb, "Pruefprotokoll", ["Hinweis"], [[p] for p in probleme] or [["Keine Konsistenzprobleme"]],
          {"Hinweis": 120}, table=False)
    sp = BASE / "stichprobe.json"
    if sp.exists():
        st = json.loads(sp.read_text(encoding="utf-8"))
        ws = sheet(wb, "Stichprobe", ["QID", "Quellentyp", "Ergebnis", "Befund"], st["ergebnisse"],
                   {"Befund": 100}, table=False)
        ws.append([])
        ws.append(["Methode", st["methode"]])
    sheet(wb, "Rechercheblöcke", ["Block", "Datei", "Einträge", "Quellen"], [list(a) for a in agents])
    path = OUT / "luftverteidigung-bestellungen.xlsx"
    wb.save(path)
    return path


# ---------------------------------------------------------------- HTML
def build_html(eintraege, quellen, best, gel):
    def q_obj(qid):
        q = quellen[qid]
        return {"id": qid, "s": q.get("stufe_einzeln"), "t": q.get("quellentyp"), "h": q.get("herausgeber"),
                "ti": q.get("titel"), "d": q.get("datum"), "u": q.get("url"), "b": q.get("belegstelle"),
                "o": bool(q.get("geoeffnet"))}

    recs = []
    for e in eintraege:
        recs.append({
            "id": e.get("id"), "sys": e.get("system"), "ver": e.get("version"),
            "alt": e.get("samp_t_alte_version"), "land": e.get("kaeuferland"), "typ": e.get("bestelltyp"),
            "st": e["status_norm"], "jb": e.get("bestellt_jahr"), "m": e.get("bestellt_menge"),
            "me": e.get("bestellt_einheit"), "mt": e.get("bestellt_menge_text"),
            "fe": e.get("feuereinheiten_normalisiert"), "feh": e.get("normalisierung_hinweis"), "wert": e.get("vertragswert_text"),
            "lief": [{"j": l.get("jahr"), "m": l.get("menge"), "e": l.get("einheit"), "t": l.get("text"),
                      "q": l.get("quellen") or []} for l in (e.get("lieferungen") or [])],
            "plan": e.get("geplante_lieferung"), "vb": e.get("stufe_bestellung"), "vl": e.get("stufe_lieferung"),
            "qb": e.get("quellen_bestellung") or [], "qp": e.get("quellen_plan") or [],
            "wid": e.get("widersprueche"), "bem": e.get("bemerkung"),
            "sum": in_summe(e), "kons": KONS.get(e.get("id"), {}).get("grund", ""),
        })
    data = {"recs": recs, "q": {k: q_obj(k) for k in quellen}, "stufen": STUFE_TEXT, "farben": STUFE_FARBE,
            "sysorder": SYSTEM_ORDER}
    tpl = (BASE / "template.html").read_text(encoding="utf-8")
    page = tpl.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    path = OUT / "luftverteidigung-bestellungen.html"
    path.write_text(page, encoding="utf-8")
    return path


def main():
    eintraege, quellen, luecken, agents = load()
    probleme = pruefe(eintraege, quellen)
    best, gel = jahressummen(eintraege)
    x = build_excel(eintraege, quellen, luecken, agents, probleme, best, gel)
    h = build_html(eintraege, quellen, best, gel)
    staatl = sum(1 for q in quellen.values() if q.get("quellentyp") == "staatlich")
    nicht_offen = sum(1 for q in quellen.values() if q.get("geoeffnet") is False)
    bericht = [
        "# Prüfbericht", "",
        f"- Datensätze: {len(eintraege)}", f"- Quellen: {len(quellen)} (staatlich: {staatl}, nicht geöffnet: {nicht_offen})",
        "", "## Rechercheblöcke", *[f"- {a}: {n} Einträge, {m} Quellen" for a, _, n, m in agents],
        "", "## Konsistenzhinweise", *([f"- {p}" for p in probleme] or ["- keine"]),
    ]
    (OUT / "pruefbericht.md").write_text("\n".join(bericht) + "\n", encoding="utf-8")
    print(x, h, f"{len(eintraege)} Einträge, {len(quellen)} Quellen, {len(probleme)} Hinweise", sep="\n")


if __name__ == "__main__":
    main()
