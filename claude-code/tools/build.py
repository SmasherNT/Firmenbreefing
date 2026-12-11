#!/usr/bin/env python3
"""Baut dist/firmenbriefing-claude-code.zip: Projektdateien für Claude Code plus Anleitung und Grafik.

  python3 claude-code/tools/build.py               Tests im entpackten Paket ausführen, dann ZIP schreiben
  python3 claude-code/tools/build.py --ohne-tests  nur ZIP schreiben

Aufgenommen werden die von Git verwalteten Projektdateien. Nicht aufgenommen: runs/, copilot-studio/,
copilot-cowork/, claude-code/ selbst und Python-Caches.
"""
import argparse, io, os, subprocess, sys, tempfile, zipfile

PAKET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(PAKET)
WURZEL = "firmenbriefing-claude-code"
AUSSCHLUSS = ("runs/", "copilot-studio/", "copilot-cowork/", "claude-code/")
ZUSATZ = (("ANLEITUNG.md", "ANLEITUNG.md"), ("architektur.png", "architektur.png"),
          ("architektur.html", "architektur.html"))
PFLICHT = ("CLAUDE.md", ".claude/settings.json", ".claude/skills/company-briefing/SKILL.md",
           "scripts/render-briefing.py", "references/modellaufteilung.json")


def projektdateien():
    out = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], check=True, capture_output=True).stdout
    for rel in sorted(p for p in out.decode().split("\0") if p):
        if rel.startswith(AUSSCHLUSS) or "__pycache__/" in rel or rel.endswith(".pyc"):
            continue
        if os.path.isfile(os.path.join(ROOT, rel)):
            yield os.path.join(ROOT, rel), rel


def bauen():
    eintraege = list(projektdateien())
    namen = {rel for _, rel in eintraege}
    fehlend = [p for p in PFLICHT if p not in namen]
    if fehlend:
        raise SystemExit("FEHLER: fehlt im Projekt: " + ", ".join(fehlend))
    eintraege += [(os.path.join(PAKET, q), z) for q, z in ZUSATZ]
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w", zipfile.ZIP_DEFLATED) as z:
        for pfad, rel in eintraege:
            info = zipfile.ZipInfo(WURZEL + "/" + rel, date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(pfad, "rb") as f:
                z.writestr(info, f.read())
    return puffer.getvalue(), len(eintraege)


def testen(daten):
    with tempfile.TemporaryDirectory() as tmp:
        zipfile.ZipFile(io.BytesIO(daten)).extractall(tmp)
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-q"],
                           cwd=os.path.join(tmp, WURZEL))
        return r.returncode == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ohne-tests", action="store_true")
    a = ap.parse_args()
    daten, n = bauen()
    if not a.ohne_tests and not testen(daten):
        print("FEHLER: Tests im entpackten Paket fehlgeschlagen, ZIP nicht geschrieben")
        return 1
    ziel = os.path.join(PAKET, "dist", WURZEL + ".zip")
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    with open(ziel, "wb") as f:
        f.write(daten)
    print("%d Dateien, %d KB -> %s" % (n, len(daten) // 1024, os.path.relpath(ziel, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
