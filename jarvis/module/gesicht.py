# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Modul gesicht: Jarvis erkennt, wer vor der Kamera sitzt – für die Begrüßung und den Ton. Standardmäßig AUS.

WICHTIG: Das ist KOMFORT, KEINE ANMELDUNG. Ein Foto des Gesichts genügt, um die Erkennung zu täuschen. Deshalb
schaltet sie in Jarvis nichts frei: keine Freigabe, keine Einstellung, keinen Zugriff. (Der Max-Klon hat das
Gesicht als Teil der Erschaffer-Prüfung benutzt; das wird bewusst nicht übernommen.)

Datenschutz (Gesichtsdaten sind biometrische Daten):
- Die Erkennung läuft im Browser (face-api.js, MIT-Lizenz, liegt in web/vendor/faceapi). Kein Foto verlässt den PC
  und kein Foto wird gespeichert.
- Gespeichert werden nur Merkmalswerte (128 Zahlen je Aufnahme) in daten/gesichter.json, nur auf diesem PC.
- Anlernen nur mit Name und ausdrücklich per Knopf. Löschen jederzeit (einzeln oder alles).
- Nie an eine KI, nie ins Internet.
"""
import datetime
import math
import os
import re
import threading

from jarvis.kern import dateien, protokoll
from jarvis.kern.einstellungen import Option
from jarvis.kern.http import JarvisFehler

NAME = "gesicht"
TITEL = "Gesicht"
OPTIONEN = [
    Option("gesicht_an", "bool", False, "sehen", "Gesichtserkennung (Komfort)",
           "Jarvis erkennt angelernte Personen für die Begrüßung. Schaltet nichts frei. Nur Merkmalswerte werden "
           "gespeichert, keine Fotos, nur auf diesem PC."),
]
LAENGE = 128
MAX_PERSONEN = 10
MAX_AUFNAHMEN = 10
SCHWELLE = 0.5            # strenger als der übliche Wert 0.6: lieber „unbekannt“ als falsch erkannt
NAME_RE = re.compile(r"^[\wäöüÄÖÜß .\-]{1,40}$")


def deskriptor_pruefen(d):
    if not isinstance(d, list) or len(d) != LAENGE:
        raise JarvisFehler(400, "Merkmalswerte müssen eine Liste mit 128 Zahlen sein.")
    out = []
    for v in d:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or abs(v) > 2:
            raise JarvisFehler(400, "Ungültige Merkmalswerte.")
        out.append(round(float(v), 6))
    return out


def abstand(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


class Gesicht(object):
    def __init__(self, app):
        self.app = app
        self.pfad = os.path.join(app.daten, "gesichter.json")
        self.sperre = threading.Lock()

    def _laden(self):
        d = dateien.json_lesen(self.pfad, {}, protokoll.fehler)
        personen = d.get("personen") if isinstance(d, dict) else None
        return [p for p in personen or [] if isinstance(p, dict) and isinstance(p.get("name"), str)
                and isinstance(p.get("aufnahmen"), list)]

    def _an(self):
        if not self.app.einstellungen.wert("gesicht_an"):
            raise JarvisFehler(409, "Gesichtserkennung ist ausgeschaltet.")

    def liste(self):
        return [{"name": p["name"], "aufnahmen": len(p["aufnahmen"]), "erstellt": p.get("erstellt", "")} for p in self._laden()]

    def anlernen(self, name, d):
        self._an()
        name = re.sub(r"\s+", " ", str(name or "")).strip()
        if not NAME_RE.match(name):
            raise JarvisFehler(400, "Bitte einen Namen (Buchstaben, Ziffern, Leerzeichen).")
        d = deskriptor_pruefen(d)
        with self.sperre:
            personen = self._laden()
            p = next((x for x in personen if x["name"].lower() == name.lower()), None)
            if p is None:
                if len(personen) >= MAX_PERSONEN:
                    raise JarvisFehler(400, "Höchstens %d Personen." % MAX_PERSONEN)
                p = {"name": name, "aufnahmen": [], "erstellt": datetime.date.today().isoformat()}
                personen.append(p)
            p["aufnahmen"] = (p["aufnahmen"] + [d])[-MAX_AUFNAHMEN:]
            dateien.json_schreiben(self.pfad, {"personen": personen})
            return {"name": p["name"], "aufnahmen": len(p["aufnahmen"])}

    def erkennen(self, d):
        self._an()
        d = deskriptor_pruefen(d)
        bester, wert = None, None
        for p in self._laden():
            for a in p["aufnahmen"]:
                if isinstance(a, list) and len(a) == LAENGE:
                    x = abstand(d, a)
                    if wert is None or x < wert:
                        bester, wert = p["name"], x
        if wert is None or wert > SCHWELLE:
            return {"name": None, "abstand": round(wert, 3) if wert is not None else None}
        return {"name": bester, "abstand": round(wert, 3)}

    def loeschen(self, name=None):
        with self.sperre:
            personen = self._laden()
            bleibt = [] if name is None else [p for p in personen if p["name"].lower() != str(name).lower()]
            dateien.json_schreiben(self.pfad, {"personen": bleibt})
            return len(personen) - len(bleibt)


def einrichten(app):
    ge = Gesicht(app)
    app.dienste["gesicht"] = ge

    def loeschen(a):
        if a.daten.get("alle") is True:
            return {"ok": True, "geloescht": ge.loeschen()}
        name = a.daten.get("name")
        if not isinstance(name, str):
            raise JarvisFehler(400, "Name fehlt.")
        return {"ok": True, "geloescht": ge.loeschen(name)}

    app.route("GET", "/api/gesicht", lambda a: {"ok": True, "an": app.einstellungen.wert("gesicht_an"), "personen": ge.liste()})
    app.route("POST", "/api/gesicht/anlernen", lambda a: dict(ge.anlernen(a.daten.get("name"), a.daten.get("deskriptor")), ok=True))
    app.route("POST", "/api/gesicht/erkennen", lambda a: dict(ge.erkennen(a.daten.get("deskriptor")), ok=True))
    app.route("POST", "/api/gesicht/loeschen", loeschen)
