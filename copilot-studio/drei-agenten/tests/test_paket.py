"""Tests für das Datenskript (briefing-grundlagen) und den HTML-Renderer (briefing-html) mit fiktiven Beispielteilen."""
import contextlib, copy, glob, importlib.util, io, json, os, re, tempfile, unittest

BASIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def modul(name, pfad):
    spec = importlib.util.spec_from_file_location(name, os.path.join(BASIS, pfad))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


B = modul("briefing", "skills/briefing-grundlagen/scripts/briefing.py")
H = modul("briefing_html", "skills/briefing-html/scripts/briefing_html.py")


def teil(nr):
    with open(glob.glob(os.path.join(BASIS, "beispiel", "%s-*.json" % nr))[0], encoding="utf-8") as f:
        return json.load(f)


def recherche(bis="07"):
    daten = None
    for nr in ("01", "02", "03", "04", "05", "06", "07"):
        daten, _ = B.zusammenfuehren(daten, teil(nr))
        if nr == bis:
            break
    return daten


def geprueft():
    d, _ = B.zusammenfuehren(recherche(), teil("08"), ersetzen=True, pruefer=True)
    return d


class Zusammenfuehren(unittest.TestCase):
    def test_quellen_werden_ueber_url_zusammengefuehrt(self):
        d = recherche()
        urls = [B.url_key(q["url"]) for q in d["quellen"]]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertEqual([q["id"] for q in d["quellen"]], ["Q%d" % i for i in range(1, len(urls) + 1)])

    def test_quelle_muss_im_selben_teil_stehen(self):
        with self.assertRaises(B.Fehler):
            B.zusammenfuehren(recherche(), {"claims": [{"id": "T9", "aussage": "x", "quellen": ["Q1"]}]})

    def test_doppelte_claim_id_braucht_ersetzen(self):
        neu = {"quellen": [{"id": "Q9", "url": "https://x.example/neu", "titel": "neu", "typ": "medien"}],
               "claims": [{"id": "T1", "aussage": "geändert", "ursprung": "fakt", "stufe": "A", "quellen": ["Q9"]}]}
        with self.assertRaises(B.Fehler):
            B.zusammenfuehren(recherche(), neu)

    def test_portfolio_felder_einzeln(self):
        d, _ = B.zusammenfuehren(recherche(), {"inhalt": {"portfolio": {"felder": [{"name": "Neu", "angebote": []}], "luecken": ["x"]}}})
        self.assertEqual([f["name"] for f in d["inhalt"]["portfolio"]["felder"]], ["Wärmepumpen", "Service", "Neu"])

    def test_pruefer_modus_protokolliert_und_behaelt_pruefung(self):
        d = geprueft()
        arten = {(x["id"], x["art"]) for x in d["pruefung"]["aenderungen"]}
        self.assertIn(("P2", "korrigiert"), arten)
        self.assertIn(("P8", "ergaenzt"), arten)
        p8 = next(c for c in d["claims"] if c["id"] == "P8")
        self.assertEqual(p8["herkunft"], "vertiefung")
        alt = next(x for x in d["pruefung"]["aenderungen"] if x["id"] == "P2")
        self.assertIn("Serienfertigung", alt["alt"])
        self.assertIn("Pilotserie", alt["neu"])

    def test_ersteller_entfernt_veraltete_pruefung(self):
        d = geprueft()
        korrektur = {"quellen": [{"id": "Q1", "url": "https://www.example.com/gb-2025.pdf", "titel": "GB", "typ": "geschaeftsbericht"}],
                     "claims": [{"id": "T2", "aussage": "Rund 2.000 Mitarbeitende.", "ursprung": "fakt", "stufe": "A", "quellen": ["Q1"], "belegstelle": "S. 14"}]}
        d2, meldung = B.zusammenfuehren(d, korrektur, ersetzen=True)
        self.assertNotIn("pruefung", d2)
        self.assertIn("Prüfung entfernt", meldung)

    def test_entfernen_im_pruefer_modus(self):
        d = geprueft()
        d2, _ = B.zusammenfuehren(d, {"entfernen": ["T6"], "entfernen_grund": "nicht belegt",
                                      "inhalt": {"unternehmen": dict(d["inhalt"]["unternehmen"], profil=[
                                          dict(z, claims=[c for c in z["claims"] if c != "T6"]) for z in d["inhalt"]["unternehmen"]["profil"]])}}, pruefer=True)
        self.assertNotIn("T6", [c["id"] for c in d2["claims"]])
        self.assertTrue(any(x["id"] == "T6" and x["art"] == "entfernt" for x in d2["pruefung"]["aenderungen"]))
        d2["pruefung"]["claims"] = [u for u in d2["pruefung"]["claims"] if u["id"] != "T6"]
        self.assertEqual(B.validieren(d2)[0], [])


class Validierung(unittest.TestCase):
    def fehler(self, d):
        return B.validieren(d)[0]

    def test_beispiele_gueltig(self):
        self.assertEqual(self.fehler(recherche()), [])
        self.assertEqual(self.fehler(geprueft()), [])

    def test_mindestregel_und_ausnahme(self):
        d = recherche()
        d["inhalt"]["cluster"]["beziehungen"] = d["inhalt"]["cluster"]["beziehungen"][:2]
        self.assertTrue(any("cluster.beziehungen" in f for f in self.fehler(d)))
        d["inhalt"]["cluster"]["ausnahmen"] = [{"regel": "cluster.beziehungen", "grund": "Nur zwei Beziehungen öffentlich belegt; Register, Bericht und Medien durchsucht."}]
        self.assertFalse(any("cluster.beziehungen" in f for f in self.fehler(d)))

    def test_keine_mindestzahl_an_angeboten_je_feld(self):
        d = recherche()
        d["inhalt"]["portfolio"]["felder"][0]["angebote"] = d["inhalt"]["portfolio"]["felder"][0]["angebote"][:1]
        d["interpretation"]["reife"] = [r for r in d["interpretation"]["reife"] if r["angebot"] != "HT-200"]
        self.assertFalse(any("Geschäftsfeld" in f and "Mindestregel" in f for f in self.fehler(d)))
        self.assertNotIn("portfolio.angebote_je_feld", B.REGELN)

    def test_ausnahme_zu_entfallener_regel_ist_nur_hinweis(self):
        d = recherche()
        d["inhalt"]["portfolio"]["ausnahmen"] = [{"regel": "portfolio.angebote_je_feld", "grund": "Das Geschäftsfeld umfasst laut Geschäftsbericht nur ein Produkt."}]
        fehler, hinweise = B.validieren(d)
        self.assertEqual(fehler, [])
        self.assertTrue(any("kann entfallen" in h for h in hinweise))

    def test_kurze_ausnahme_und_unbekannte_regel(self):
        d = recherche()
        d["inhalt"]["portfolio"]["ausnahmen"] = [{"regel": "portfolio.medien", "grund": "nichts"}, {"regel": "egal", "grund": "x" * 50}]
        f = self.fehler(d)
        self.assertTrue(any("konkreten Grund" in x for x in f))
        self.assertTrue(any("unbekannte Regel" in x for x in f))

    def test_b_zeile_status_quellentyp(self):
        d = recherche()
        d["inhalt"]["portfolio"]["felder"][1]["angebote"][0]["claims"] = ["P4"]
        d["inhalt"]["portfolio"]["felder"][0]["angebote"][0]["status_stufe"] = "aktuelles Portfolio"
        d["quellen"][0].pop("typ")
        f = self.fehler(d)
        self.assertTrue(any("nur auf B-Claims" in x for x in f))
        self.assertTrue(any("status_stufe" in x for x in f))
        self.assertTrue(any("typ muss" in x for x in f))

    def test_netzwerk_regeln(self):
        d = recherche()
        b = d["inhalt"]["cluster"]["beziehungen"]
        b[0]["datum"] = "laufend"
        b[1]["typ"] = "Freundschaft"
        b[2]["produkte"] = ["Gibt es nicht"]
        f = self.fehler(d)
        self.assertTrue(any("JJJJ-MM" in x for x in f))
        self.assertTrue(any("typ muss" in x and "Beziehung" in x for x in f))
        self.assertTrue(any("kein Angebot" in x for x in f))

    def test_matrix_regeln(self):
        d = recherche()
        z = d["inhalt"]["markt"]["vergleich"]["zeilen"]
        z[0]["zellen"]["temp"]["wert"] = "150"
        z[1]["zellen"]["einsatz"]["stufe"] = 9
        f = self.fehler(d)
        self.assertTrue(any("Zahlenwert" in x for x in f))
        self.assertTrue(any("definierten Stufen" in x for x in f))

    def test_praesenz_und_jv_kontrolle(self):
        d = recherche()
        akt = d["inhalt"]["markt"]["praesenz"][0]["aktivitaeten"][0]
        akt.update(betreiber="jv", kontrolle="gemeinsam")
        self.assertTrue(any("kontrollbeleg" in x for x in self.fehler(d)))
        akt["funktion"] = "Lager"
        self.assertTrue(any("funktion" in x for x in self.fehler(d)))

    def test_fokus_regeln(self):
        d = recherche()
        f = d["inhalt"]["fokus"][0]
        f["kennzahlen"][0]["wert"] = "1.200"
        f["fragen"] = ["nur Text"]
        f["ausnahmen"] = []
        fehler = self.fehler(d)
        self.assertTrue(any("Zahlenwert" in x for x in fehler))
        self.assertTrue(any("fragen müssen Objekte" in x for x in fehler))
        self.assertTrue(any("fokus.kennzahlen" in x for x in fehler))

    def test_reife_und_praesenzstufen(self):
        d = recherche()
        d["interpretation"]["reife"][0]["angebot"] = "Unbekannt"
        d["interpretation"]["praesenz"][0]["stufe"] = 7
        f = self.fehler(d)
        self.assertTrue(any("kein Angebot im Portfolio" in x for x in f))
        self.assertTrue(any("1 bis 5" in x for x in f))


class Auswertung(unittest.TestCase):
    def test_beispiel_unvollstaendig_wegen_nicht_erreichbarer_quelle(self):
        d = geprueft()
        ergebnis, aus = B.auswerten(d)
        self.assertEqual(ergebnis, "unvollstaendig")
        self.assertEqual(aus["offen"], ["H1"])
        self.assertEqual(aus["korrigiert"], ["P2"])
        self.assertEqual(aus["aus_vertiefung"], ["P8"])

    def test_abweichend_laesst_scheitern(self):
        d = geprueft()
        for u in d["pruefung"]["claims"]:
            if u["id"] == "M2":
                u["urteil"] = "abweichend"
        self.assertEqual(B.auswerten(d)[0], "nicht_bestanden")

    def test_bestanden_wenn_alles_im_original(self):
        d = geprueft()
        d["pruefung"]["claims"] = [{"id": c["id"], "urteil": "im_original_bestaetigt"} for c in d["claims"]]
        d["pruefung"]["ableitungen"] = [{"id": i["id"], "urteil": "gestuetzt"} for i in B.interpretationen(d)]
        self.assertEqual(B.auswerten(d)[0], "bestanden")

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "openpyxl nicht installiert")
    def test_excel_rundreise(self):
        d = geprueft()
        with tempfile.TemporaryDirectory() as t:
            pfad = os.path.join(t, "d.xlsx")
            B.excel(d, pfad)
            self.assertEqual(B.einlesen(pfad), d)


class Html(unittest.TestCase):
    def test_alle_bausteine_und_reiter(self):
        s = H.rendern(recherche())
        for anker in ("executive-summary", "current-developments", "company-overview", "briefing-portfolio", "briefing-company-network",
                      "briefing-regional-presence", "briefing-capability-matrix", "page-profile", "page-focus-waermepumpen", "page-sources", "abnahme"):
            self.assertIn('id="%s"' % anker, s, anker)
        self.assertIn("Ungeprüfte Faktenbasis", s)
        self.assertNotIn('id="pruefbericht"', s)
        self.assertIsNone(re.search(r"__[A-Z_]+__", s), "Platzhalter der Vorlage nicht ersetzt")

    def test_abgleich_in_datenluecken(self):
        s = H.rendern(recherche())
        self.assertIn("Abgleich mit den Angaben des Unternehmens", s)
        self.assertIn("Bewusst weggelassen: HT-100", s)

    def test_netzwerkdaten_vollstaendig(self):
        s = H.rendern(recherche())
        roh = re.search(r'<script type="application/json" class="cn-data">(.*?)</script>', s, re.S).group(1)
        netz = json.loads(roh)
        self.assertEqual(netz["target_id"], "target")
        self.assertEqual(len(netz["edges"]), 3)
        arten = {n["label"]: n["kind"] for n in netz["nodes"]}
        self.assertEqual(arten["Muster Holding AG"], "owner")
        self.assertEqual(arten["Beispiel Kälte AG"], "jv")
        self.assertEqual(arten["Musterwerk"], "target")

    def test_geprueft_zeigt_bericht_aenderungen_und_urteile(self):
        s = H.rendern(geprueft())
        self.assertIn('id="pruefbericht"', s)
        self.assertIn("Änderungsprotokoll", s)
        self.assertIn("Prüfung unvollständig", s)
        self.assertIn('class="claim pv-ok" href="#P2"', s)
        self.assertIn("neu aus der Vertiefung", s)

    def test_datenblock_rundreise_und_escaping(self):
        d = recherche()
        d["claims"][0]["aussage"] = "Böse </script><script>alert(1)</script> & Co"
        s = H.rendern(d)
        self.assertNotIn("<script>alert(1)</script>", s)
        self.assertEqual(B.extrahieren(s), d)

    def test_kein_html_bei_fehlern(self):
        d = recherche()
        d["auftrag"]["stichtag"] = "gestern"
        with self.assertRaises(H.B.Fehler):
            H.rendern(d)

    def test_modulauftrag_nur_portfolio(self):
        d = recherche(bis="03")
        d["auftrag"].update(modus="modul", module=["portfolio"], personen=[], fokus=[])
        d["inhalt"].pop("personen")
        d["inhalt"].pop("unternehmen")
        d["claims"] = [c for c in d["claims"] if c["id"].startswith("P")]
        s = H.rendern(d)
        self.assertIn("Ungeprüfte Faktenbasis<", s)
        self.assertNotIn("Ungeprüfte Faktenbasis &amp; Analysteninterpretation", s)
        self.assertIn("Ungeprüfte Faktenbasis &amp; Analysteninterpretation", H.rendern(recherche()))
        self.assertIn("Modulauftrag: Portfolio", s)
        self.assertIn('id="briefing-portfolio"', s)
        self.assertNotIn('id="executive-summary"', s)
        self.assertNotIn('id="page-profile"', s)

    def test_kommandozeile_mit_excel_oder_json(self):
        d = geprueft()
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            pfad = os.path.join(t, "d.json")
            B.speichere(pfad, d)
            self.assertEqual(H.main(["--daten", pfad, "--out", os.path.join(t, "b.html")]), 0)
            self.assertEqual(B.main(["validieren", "--daten", pfad]), 0)



class Belegstellen(unittest.TestCase):
    def test_platzhalter_ist_fehler_seitenangabe_nicht(self):
        d = recherche()
        d["claims"][0]["belegstelle"] = "Siehe angegebene Quelle und Abschnitt."
        d["claims"][1]["belegstelle"] = "Quelle"
        d["claims"][2]["belegstelle"] = "S. 7"
        f = B.validieren(d)[0]
        self.assertTrue(any(d["claims"][0]["id"] in x and "Platzhalter" in x for x in f))
        self.assertTrue(any(d["claims"][1]["id"] in x and "Platzhalter" in x for x in f))
        self.assertFalse(any(d["claims"][2]["id"] + ":" in x for x in f))

    def test_a_claim_ohne_belegstelle_ist_fehler(self):
        d = recherche()
        a = next(c for c in d["claims"] if c["stufe"] == "A")
        a.pop("belegstelle", None)
        self.assertTrue(any(a["id"] in x and "ohne belegstelle" in x for x in B.validieren(d)[0]))

    def test_gleiche_belegstelle_bei_vielen_quellen(self):
        d = recherche()
        for c in d["claims"][:6]:
            c["belegstelle"] = "Abschnitt im Artikel zu den Zahlen"
        self.assertTrue(any("Dieselbe belegstelle" in x for x in B.validieren(d)[0]))


class Abgleich(unittest.TestCase):
    def setUp(self):
        self.d = recherche()
        self.ab = self.d["inhalt"]["portfolio"]["abgleich"]

    def test_beispiel_ist_vollstaendig_abgeglichen(self):
        self.assertEqual(B.abgleich_offen(self.d), ([], []))

    def test_fehlendes_segment_ist_fehler_ausser_zugeordnet_oder_weggelassen(self):
        self.ab["segmente"].append("Kältetechnik")
        self.assertTrue(any("Kältetechnik" in x and "Segment" in x for x in B.validieren(self.d)[0]))
        self.d["inhalt"]["portfolio"]["felder"][0]["segment"] = "Kältetechnik"
        self.assertFalse(any("Kältetechnik" in x for x in B.validieren(self.d)[0]))
        self.d["inhalt"]["portfolio"]["felder"][0].pop("segment")
        self.ab["weggelassen"].append({"name": "Kältetechnik", "grund": "Segment ohne eigene Produkte, nur Vertrieb von Partnergeräten."})
        self.assertFalse(any("Kältetechnik" in x for x in B.validieren(self.d)[0]))

    def test_fehlende_produktfamilie_ist_hinweis_kein_fehler(self):
        self.ab["produktfamilien"].append({"name": "HT-800", "segment": "Wärmepumpen"})
        fehler, hinweise = B.validieren(self.d)
        self.assertFalse(any("HT-800" in x for x in fehler))
        self.assertTrue(any("HT-800" in x for x in hinweise))
        self.assertIn("noch nicht aufgenommen: HT-800", B.stand(self.d))

    def test_namen_werden_tolerant_verglichen(self):
        self.assertTrue(B.passt("Lynx", ["Lynx KF41"]))
        self.assertTrue(B.passt("Boxer 8x8", ["Boxer"]))
        self.assertFalse(B.passt("Munition", ["Großkalibermunition"]))

    def test_ohne_abgleich_mindestregel(self):
        self.d["inhalt"]["portfolio"].pop("abgleich")
        self.assertTrue(any("portfolio.abgleich" in x for x in B.validieren(self.d)[0]))


class Ablauf(unittest.TestCase):
    """Modul für Modul: Grundrecherche, Vertiefung 1, ggf. Vertiefung 2, dann nächstes Modul."""

    def test_reihenfolge_mit_vertiefung_je_modul(self):
        d = recherche()
        d["phasen"] = {"auftrag": "fertig"}
        self.assertEqual(B.naechster_schritt(d), "Grundrecherche firmenbasis")
        d["phasen"]["firmenbasis"] = "basis"
        self.assertEqual(B.naechster_schritt(d), "Vertiefungsrunde 1 firmenbasis")
        d["phasen"]["firmenbasis"] = "vertieft"
        self.assertTrue(B.naechster_schritt(d).startswith("Vertiefungsrunde 2 firmenbasis"))
        d["phasen"]["firmenbasis"] = "fertig"
        self.assertEqual(B.naechster_schritt(d), "Grundrecherche person")
        for p in B.phasenfolge(d)[:-1]:
            d["phasen"][p] = "fertig"
        self.assertEqual(B.naechster_schritt(d), "Interpretation erstellen")
        d["phasen"]["interpretation"] = "fertig"
        self.assertTrue(B.naechster_schritt(d).startswith("Alle Module fertig"))

    def test_fokus_je_thema_und_unbekannter_status(self):
        d = recherche()
        self.assertIn("fokus:%s" % d["auftrag"]["fokus"][0]["id"], B.phasenfolge(d))
        d["phasen"]["portfolio"] = "halb"
        self.assertTrue(any("phasen.portfolio" in h for h in B.validieren(d)[1]))


class Vertiefungsrunde(unittest.TestCase):
    """Agent 1 vertieft einen fertigen Stand mehrfach mit --ergaenzen; nichts geht verloren."""

    def teil(self, feld, angebote, claims, quellen):
        return {"quellen": quellen, "claims": claims, "inhalt": {"portfolio": {"felder": [{"name": feld, "angebote": angebote}]}}}

    def setUp(self):
        self.d = recherche()
        self.feld = self.d["inhalt"]["portfolio"]["felder"][0]
        self.vorher = [a["name"] for a in self.feld["angebote"]]
        self.naechste = B.naechste_ids(self.d)["P"]
        q = [{"id": "Q1", "url": "https://example.com/neu-%s" % self.naechste, "titel": "Neue Quelle", "typ": "fachmedien",
              "datum": "2026-11-01", "geoeffnet": True}]
        c = [{"id": self.naechste, "aussage": "Neues Angebot laut Fachmedium.", "quellen": ["Q1"], "stufe": "A",
              "belegstelle": "Absatz 1", "status": "vorgestellt", "ursprung": "medien"}]
        erstes = self.vorher[0]
        self.teil_neu = self.teil(self.feld["name"], [
            {"name": "Neues System Z", "anwendung": "Test", "eigenschaften": "Test", "status_stufe": "prototyp",
             "status": "Prototyp laut Fachmedium, 2026-11", "claims": [self.naechste]},
            {"name": erstes, "status": "Neuer Beleg laut Fachmedium, 2026-11", "claims": [self.naechste]}], c, q)

    def test_ergaenzen_behaelt_vorhandenes_und_meldet_neues(self):
        d, meldung = B.zusammenfuehren(self.d, self.teil_neu, ergaenzen_modus=True)
        namen = [a["name"] for a in d["inhalt"]["portfolio"]["felder"][0]["angebote"]]
        self.assertEqual(namen, self.vorher + ["Neues System Z"])
        erstes = d["inhalt"]["portfolio"]["felder"][0]["angebote"][0]
        self.assertIn(self.naechste, erstes["claims"])
        self.assertTrue(erstes.get("status_stufe") and erstes.get("anwendung"))
        self.assertEqual(erstes["status"], "Neuer Beleg laut Fachmedium, 2026-11")
        self.assertIn("portfolio.felder.angebote +1 (Neues System Z)", meldung)

    def test_ohne_ergaenzen_wird_das_feld_ersetzt(self):
        d, _ = B.zusammenfuehren(self.d, self.teil_neu)
        self.assertEqual(len(d["inhalt"]["portfolio"]["felder"][0]["angebote"]), 2)

    def test_zweite_runde_ohne_neues(self):
        d, _ = B.zusammenfuehren(self.d, self.teil_neu, ergaenzen_modus=True)
        vorher = json.dumps(d, sort_keys=True)
        d, meldung = B.zusammenfuehren(d, copy.deepcopy(self.teil_neu), ergaenzen_modus=True)
        self.assertIn("neu im Inhalt: nichts", meldung)
        self.assertEqual(json.dumps(d, sort_keys=True), vorher)

    def test_ergaenzen_mit_neuer_beziehung_und_pruefer(self):
        d = geprueft()
        akteur = d["inhalt"]["cluster"]["akteure"][0]["name"]
        anzahl = len(d["inhalt"]["cluster"]["beziehungen"])
        cid = B.naechste_ids(d)["C"]
        teil = {"quellen": [{"id": "Q1", "url": "https://example.com/kooperation", "titel": "Kooperation", "typ": "pressemitteilung",
                             "datum": "2026-11-02", "geoeffnet": True}],
                "claims": [{"id": cid, "aussage": "Kooperation vereinbart.", "quellen": ["Q1"], "stufe": "A", "belegstelle": "Absatz 1",
                            "status": "vereinbart", "ursprung": "unternehmen"}],
                "inhalt": {"cluster": {"beziehungen": [{"von": d["auftrag"]["kurzname"], "zu": akteur, "typ": "Kooperation",
                                                        "art": "direkt", "datum": "2026-11", "gegenstand": "Test", "claims": [cid]}]}}}
        d, meldung = B.zusammenfuehren(d, teil, pruefer=True, ergaenzen_modus=True)
        self.assertEqual(len(d["inhalt"]["cluster"]["beziehungen"]), anzahl + 1)
        self.assertTrue(d.get("pruefung"))
        self.assertTrue(any(x.get("id") == cid and x.get("art") == "ergaenzt" for x in d["pruefung"]["aenderungen"]))

    def test_stand_zeigt_felder_ids_und_hinweise(self):
        text = B.stand(self.d)
        self.assertIn("nächste freie IDs: ", text)
        self.assertIn(self.naechste, text)
        self.assertIn("%s (%d): " % (self.feld["name"], len(self.vorher)), text)

    def test_kommandozeile_stand_und_ergaenzen(self):
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()) as out:
            pd, pt = os.path.join(t, "d.json"), os.path.join(t, "t.json")
            B.speichere(pd, self.d)
            B.speichere(pt, self.teil_neu)
            self.assertEqual(B.main(["zusammenfuehren", "--daten", pd, "--teil", pt, "--ergaenzen"]), 0)
            self.assertEqual(B.main(["stand", "--daten", pd]), 0)
        self.assertIn("Neues System Z", out.getvalue())


class Paket(unittest.TestCase):
    """Was der Agent Builder beim Hochladen eines Skills verlangt."""

    @classmethod
    def setUpClass(cls):
        cls.build = modul("build", "tools/build.py")

    def test_skills_nur_erlaubte_dateitypen(self):
        for wurzel, _, dateien in os.walk(os.path.join(BASIS, "skills")):
            for d in dateien:
                if "__pycache__" in wurzel or d.endswith(".pyc"):
                    continue
                with self.subTest(datei=os.path.join(wurzel, d)):
                    self.assertIn(os.path.splitext(d)[1].lower(), self.build.ERLAUBT)

    def test_html_skill_enthaelt_nur_md_und_py(self):
        ordner = os.path.join(BASIS, "skills", "briefing-html")
        typen = {os.path.splitext(rel)[1] for _, rel in self.build.dateien(ordner)}
        self.assertEqual(typen, {".md", ".py"})

    def test_vorlagen_py_passt_zu_html_vorlagen(self):
        with open(os.path.join(BASIS, self.build.VORLAGEN_ZIEL), "rb") as f:
            self.assertEqual(f.read(), self.build.vorlagen_py())


if __name__ == "__main__":
    unittest.main()
