# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Baut das Release-Paket von FreeJarvis:  python werkzeuge/release.py

Packt nur, was ausgeliefert werden soll, und bricht ab, wenn etwas nicht stimmt:
  1. Version ohne „-dev“ (außer mit --entwurf)
  2. keine persönlichen Dateien (daten/, Persona, Gedächtnis, Schlüssel, Zertifikate, Gesichter …)
  3. keine Geheimnisse im Inhalt (API-Schlüssel, private Schlüssel, E-Mail-Adressen)
  4. mitgelieferte Bibliotheken unverändert (web/vendor/PRUEFSUMMEN.txt)
  5. alle Tests grün (außer mit --ohne-tests)
Ergebnis: release/FreeJarvis-<version>.zip, dazu .sha256. Im Paket liegt INHALT.sha256 mit der Prüfsumme jeder Datei.
Nur Standardbibliothek.
"""
import argparse
import hashlib
import io
import os
import re
import subprocess
import sys
import zipfile

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)

MITNEHMEN = ["jarvis", "web", "tests", "docs", "dienst", "werkzeuge", "start.bat", "start.sh", "README.md", "CHANGELOG.md",
             "Project-FreeJarvis-Handbuch.pdf",
             "LICENSE", "Rechtshinweis.txt", "SECURITY.md", "Dockerfile", "docker-compose.yml", ".dockerignore"]
NIE_ORDNER = {"daten", "__pycache__", ".git", "release", "node_modules", "gesichter", "stimme_cache", "tls", "arbeit",
              "plugins", "sicherung"}
NIE_DATEI = re.compile(r"(?i)(^persona\.txt$|^gedaechtnis\.(txt|json)$|^schluessel|^einstellungen\.json$|\.key$|\.key\.json$"
                       r"|^ubuntu\.tar|\.pyc$|\.log$|\.defekt-|^\.tmp-|^geraete\.json$|^bot_schluessel|\.p12$|\.pfx$)")
GEHEIM = [
    (re.compile(rb"sk-ant-[A-Za-z0-9_-]{20,}"), "Claude-Schlüssel"),
    (re.compile(rb"sk-(?:proj-)?[A-Za-z0-9]{32,}"), "OpenAI-Schlüssel"),
    (re.compile(rb"-----BEGIN (?:RSA |EC |)PRIVATE KEY-----"), "privater Schlüssel"),
    (re.compile(rb"ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"), "GitHub-Token"),
    (re.compile(rb"AKIA[0-9A-Z]{16}"), "AWS-Schlüssel"),
    (re.compile(rb"eyJ[A-Za-z0-9_-]{20,}\.eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}"), "Token (JWT, z. B. Home Assistant)"),
    (re.compile(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.(?:de|com|net|org|io|eu|at|ch)\b"), "E-Mail-Adresse"),
]
# Bewusst erlaubt: Beispiel-Adressen in Tests/Doku und Platzhalter in Lizenzen fremder Bibliotheken.
# Jeder Eintrag ist ein konkreter Testwert (erfundene Domains, Alphabet-Schlüssel), keine ganze Datei.
ERLAUBT = re.compile(rb"(@example\.(?:com|org|de)|noreply@|@users\.noreply\.github\.com|sk-ant-test|sk-ant-umzug|sk-bot-geheim"
                     rb"|sk-ant-schein|sk-test|@localhost|sk-ant-api03-abcdefghijklmnopqrstuvwxyz"
                     rb"|@evil\.de|@beispiel\.de|@firma\.de|@x\.de|@b\.de)")
TEXT = {".py", ".js", ".html", ".css", ".md", ".txt", ".json", ".webmanifest", ".bat", ".sh", ".ps1", ".service", ".yml",
        ".svg", ".mjs", ""}


def dateien():
    out = []
    for eintrag in MITNEHMEN:
        voll = os.path.join(WURZEL, eintrag)
        if os.path.isfile(voll):
            out.append(eintrag)
            continue
        for ordner, unter, namen in os.walk(voll):
            unter[:] = sorted(u for u in unter if u.lower() not in NIE_ORDNER)
            for n in sorted(namen):
                out.append(os.path.relpath(os.path.join(ordner, n), WURZEL).replace("\\", "/"))
    return out


def pruefen(liste):
    fehler = []
    for rel in liste:
        teile = rel.split("/")
        if any(t.lower() in NIE_ORDNER for t in teile[:-1]) or NIE_DATEI.search(teile[-1]):
            fehler.append("persönliche/unerwünschte Datei: " + rel)
            continue
        if os.path.splitext(rel)[1].lower() in TEXT:
            with open(os.path.join(WURZEL, rel), "rb") as f:
                inhalt = f.read()
            for muster, art in GEHEIM:
                for m in muster.finditer(inhalt):
                    umgebung = inhalt[max(0, m.start() - 40):m.end() + 40]
                    if not ERLAUBT.search(umgebung):
                        fehler.append("%s in %s: %s…" % (art, rel, m.group(0)[:12].decode("ascii", "replace")))
    return fehler


def vendor_pruefen():
    fehler = []
    pfad = os.path.join(WURZEL, "web", "vendor", "PRUEFSUMMEN.txt")
    with open(pfad, encoding="utf-8") as f:
        for zeile in f:
            if not zeile.strip():
                continue
            soll, datei = zeile.strip().split(None, 1)
            datei = datei.lstrip("*")
            with open(os.path.join(WURZEL, "web", "vendor", datei), "rb") as d:
                if hashlib.sha256(d.read()).hexdigest() != soll:
                    fehler.append("Bibliothek verändert: " + datei)
    return fehler


def main():
    p = argparse.ArgumentParser(description="FreeJarvis-Release bauen")
    p.add_argument("--entwurf", action="store_true", help="auch mit -dev-Version bauen")
    p.add_argument("--ohne-tests", action="store_true", help="Tests überspringen (nicht für echte Releases)")
    p.add_argument("--ziel", default=os.path.join(WURZEL, "release"))
    a = p.parse_args()
    from jarvis import VERSION
    print("Project FreeJarvis %s · Release bauen" % VERSION)
    if VERSION.endswith("-dev") and not a.entwurf:
        sys.exit("Abbruch: Version %s ist eine Entwicklerfassung (oder --entwurf angeben)." % VERSION)
    liste = dateien()
    fehler = pruefen(liste) + vendor_pruefen()
    if fehler:
        print("Abbruch – das darf nicht ins Paket:")
        for f in fehler:
            print("  - " + f)
        sys.exit(1)
    print("  geprüft: %d Dateien, nichts Persönliches, keine Geheimnisse, Bibliotheken unverändert" % len(liste))
    if not a.ohne_tests:
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=WURZEL,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        letzte = (r.stderr.strip().splitlines() or ["?"])[-1]
        if r.returncode != 0:
            print(r.stderr[-3000:])
            sys.exit("Abbruch: Tests nicht grün (%s)." % letzte)
        print("  Tests: " + letzte)
    os.makedirs(a.ziel, exist_ok=True)
    name = "FreeJarvis-%s" % VERSION
    zipfad = os.path.join(a.ziel, name + ".zip")
    inhalt = io.StringIO()
    with zipfile.ZipFile(zipfad, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel in liste:
            with open(os.path.join(WURZEL, rel), "rb") as f:
                daten = f.read()
            inhalt.write("%s  %s\n" % (hashlib.sha256(daten).hexdigest(), rel))
            info = zipfile.ZipInfo(name + "/" + rel, date_time=(2026, 1, 1, 0, 0, 0))   # feste Zeit: gleiche Dateien, gleiches Paket
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if rel.endswith(".sh") else 0o644) << 16
            z.writestr(info, daten)
        z.writestr(zipfile.ZipInfo(name + "/INHALT.sha256", date_time=(2026, 1, 1, 0, 0, 0)), inhalt.getvalue())
    with open(zipfad, "rb") as f:
        summe = hashlib.sha256(f.read()).hexdigest()
    with open(zipfad + ".sha256", "w", encoding="ascii", newline="\n") as f:
        f.write("%s  %s\n" % (summe, os.path.basename(zipfad)))
    print("  fertig: %s (%.1f MB)" % (zipfad, os.path.getsize(zipfad) / 1e6))
    print("  SHA-256: %s" % summe)


if __name__ == "__main__":
    main()
