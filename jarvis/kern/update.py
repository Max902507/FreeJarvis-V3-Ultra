# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Update einspielen, ohne dass etwas verloren geht.

Ein Update ist das normale Release-Paket (FreeJarvis-<version>.zip). Ablauf:
  1. Prüfen: Aufbau des Pakets, Prüfsumme JEDER Datei gegen INHALT.sha256 im Paket, Version, keine fremden Pfade.
     Angezeigt wird die SHA-256 des ganzen Pakets: Vergleiche sie mit der veröffentlichten (Datei .sha256).
  2. Sichern: Die bisherigen Programmdateien kommen als .zip nach sicherung/ (Rückweg, falls etwas nicht passt).
  3. Ersetzen: Nur Programmdateien (jarvis/, web/, docs/, tests/, dienst/, werkzeuge/, Start- und Textdateien).
     NIE angefasst werden daten/ (Einstellungen, Schlüssel, Gedächtnis, Gespräche, Geräte, Zertifikate),
     plugins/, sicherung/ und release/.
  4. Geht beim Ersetzen etwas schief, wird die Sicherung sofort zurückgespielt.
Danach Jarvis neu starten (Knopf in den Einstellungen oder Fenster schließen und start.bat).
Auch ohne Oberfläche:  python -m jarvis --update FreeJarvis-3.0.1.zip
"""
import datetime
import hashlib
import io
import os
import re
import shutil
import zipfile

from .pfade import WURZEL, innerhalb

PROGRAMM_ORDNER = ("jarvis", "web", "docs", "tests", "dienst", "werkzeuge")
PROGRAMM_DATEIEN = ("start.bat", "start.sh", "README.md", "CHANGELOG.md", "LICENSE", "Rechtshinweis.txt", "SECURITY.md",
                    "Dockerfile", "docker-compose.yml", ".dockerignore",
                    "Project-FreeJarvis-Handbuch.pdf")
NIE = ("daten", "plugins", "sicherung", "release")
MAX_UPDATE = 80_000_000
MAX_ENTPACKT = 300_000_000


class UpdateFehler(Exception):
    pass


def _version(text):
    return tuple(int(x) for x in re.findall(r"\d+", str(text or "0"))[:3])


def pruefen(zip_bytes, jetzt_version):
    """Prüft ein Update-Paket. Gibt {"version", "dateien", "sha256", "gleich"} zurück oder wirft UpdateFehler."""
    if len(zip_bytes) > MAX_UPDATE:
        raise UpdateFehler("Das Paket ist zu groß.")
    try:
        z = zipfile.ZipFile(io.BytesIO(zip_bytes))
    except zipfile.BadZipFile:
        raise UpdateFehler("Das ist keine gültige .zip-Datei.")
    namen = [i.filename for i in z.infolist() if not i.is_dir()]
    oben = {n.split("/", 1)[0] for n in namen}
    if len(oben) != 1 or not re.match(r"^FreeJarvis-\d+\.\d+\.\d+$", list(oben)[0]):
        raise UpdateFehler("Das ist kein Project-FreeJarvis-Paket (erwartet: ein Ordner FreeJarvis-x.y.z).")
    kopf = list(oben)[0]
    version = kopf.split("-", 1)[1]
    if sum(i.file_size for i in z.infolist()) > MAX_ENTPACKT:
        raise UpdateFehler("Entpackt zu groß.")
    try:
        inhalt = z.read(kopf + "/INHALT.sha256").decode("utf-8")
    except KeyError:
        raise UpdateFehler("INHALT.sha256 fehlt: Das Paket ist unvollständig oder nicht vom Release-Skript.")
    liste = {}
    for zeile in inhalt.splitlines():
        m = re.match(r"^([0-9a-f]{64})  (.+)$", zeile.strip())
        if m:
            liste[m.group(2)] = m.group(1)
    if not liste:
        raise UpdateFehler("INHALT.sha256 ist leer.")
    for rel, soll in liste.items():
        teile = rel.split("/")
        if rel.startswith("/") or ":" in rel or "\\" in rel or any(t in ("", ".", "..") for t in teile):
            raise UpdateFehler("Unzulässiger Pfad im Paket: %s" % rel[:80])
        if teile[0] in NIE:
            raise UpdateFehler("Das Paket enthält %s/ – das darf ein Update nie überschreiben." % teile[0])
        if teile[0] not in PROGRAMM_ORDNER and rel not in PROGRAMM_DATEIEN:
            raise UpdateFehler("Unerwartete Datei im Paket: %s" % rel[:80])
        try:
            ist = hashlib.sha256(z.read(kopf + "/" + rel)).hexdigest()
        except KeyError:
            raise UpdateFehler("Datei fehlt im Paket: %s" % rel[:80])
        if ist != soll:
            raise UpdateFehler("Prüfsumme falsch: %s. Das Paket ist beschädigt oder verändert." % rel[:80])
    zusaetzlich = [n for n in namen if n != kopf + "/INHALT.sha256" and n[len(kopf) + 1:] not in liste]
    if zusaetzlich:
        raise UpdateFehler("Datei ohne Prüfsumme im Paket: %s" % zusaetzlich[0][:80])
    m = re.search(r'VERSION = "([^"]+)"', z.read(kopf + "/jarvis/__init__.py").decode("utf-8"))
    if not m or m.group(1) != version:
        raise UpdateFehler("Version im Paketnamen und im Programm passen nicht zusammen.")
    if _version(version) < _version(jetzt_version):
        raise UpdateFehler("Das Paket (%s) ist älter als deine Version (%s). Zurück geht es über sicherung/." % (version, jetzt_version))
    return {"version": version, "dateien": len(liste), "sha256": hashlib.sha256(zip_bytes).hexdigest(),
            "gleich": _version(version) == _version(jetzt_version), "_zip": z, "_kopf": kopf, "_liste": liste}


def _programmdateien(wurzel):
    out = []
    for o in PROGRAMM_ORDNER:
        for root, dirs, files in os.walk(os.path.join(wurzel, o)):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                if not f.endswith(".pyc"):
                    out.append(os.path.relpath(os.path.join(root, f), wurzel).replace("\\", "/"))
    out += [f for f in PROGRAMM_DATEIEN if os.path.isfile(os.path.join(wurzel, f))]
    return out


def sichern(wurzel, version):
    ziel_ordner = os.path.join(wurzel, "sicherung")
    os.makedirs(ziel_ordner, exist_ok=True)
    ziel = os.path.join(ziel_ordner, "FreeJarvis-%s_vor-update_%s.zip" % (version, datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")))
    with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in _programmdateien(wurzel):
            z.write(os.path.join(wurzel, rel), rel)
    return ziel


def _zurueckspielen(wurzel, sicherung):
    with zipfile.ZipFile(sicherung) as z:
        for rel in z.namelist():
            voll = os.path.join(wurzel, *rel.split("/"))
            os.makedirs(os.path.dirname(voll), exist_ok=True)
            with open(voll, "wb") as f:
                f.write(z.read(rel))


def installieren(zip_bytes, jetzt_version, wurzel=None):
    """Prüft, sichert und ersetzt die Programmdateien. Gibt einen Bericht zurück."""
    wurzel = wurzel or WURZEL
    p = pruefen(zip_bytes, jetzt_version)
    z, kopf, liste = p.pop("_zip"), p.pop("_kopf"), p.pop("_liste")
    sicherung = sichern(wurzel, jetzt_version)
    alt = set(_programmdateien(wurzel))
    try:
        for rel in liste:
            voll = os.path.join(wurzel, *rel.split("/"))
            if not innerhalb(wurzel, voll):
                raise UpdateFehler("Unzulässiger Pfad.")
            os.makedirs(os.path.dirname(voll), exist_ok=True)
            tmp = voll + ".update-neu"
            with open(tmp, "wb") as f:
                f.write(z.read(kopf + "/" + rel))
            os.replace(tmp, voll)
        # Programmdateien, die es in der neuen Version nicht mehr gibt, entfernen (nur in Programmordnern)
        for rel in sorted(alt - set(liste)):
            if rel.split("/")[0] in PROGRAMM_ORDNER:
                try:
                    os.remove(os.path.join(wurzel, *rel.split("/")))
                except OSError:
                    pass
    except Exception as e:
        _zurueckspielen(wurzel, sicherung)
        raise UpdateFehler("Update abgebrochen, der alte Stand ist wiederhergestellt (%s)." % e)
    for root, dirs, files in os.walk(os.path.join(wurzel, "jarvis")):
        if os.path.basename(root) == "__pycache__":
            shutil.rmtree(root, ignore_errors=True)
    p["sicherung"] = os.path.relpath(sicherung, wurzel).replace("\\", "/")
    return p
