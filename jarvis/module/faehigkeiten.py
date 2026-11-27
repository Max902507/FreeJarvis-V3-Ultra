# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Modul faehigkeiten: gelungene Missionen als Vorlage speichern und wiederverwenden.

Eine Fähigkeit ist ein benannter Auftrag (optional mit Bot). Speichern: nach einer Mission „Als Fähigkeit speichern“
(POST /api/faehigkeiten mit mission=<id>) oder direkt mit Name und Auftrag. Starten: im Chat „Fähigkeit: Name“,
optional mit Zusatz („Fähigkeit: Wochenbericht für das Projekt Garten“), oder per Zeitplan.

Bewusst ohne „heimliches Lernen“: Jarvis schlägt nichts vor und ändert keine Fähigkeit selbst. Du siehst und
bestimmst, was gespeichert ist (daten/faehigkeiten.json).
"""
import datetime
import os
import re
import threading

from jarvis.kern import dateien, protokoll
from jarvis.kern.http import JarvisFehler

NAME = "faehigkeiten"
TITEL = "Fähigkeiten"
OPTIONEN = []
START_RE = re.compile(r"^\s*(?:fähigkeit|faehigkeit|skill)\s*:\s*(.+)$", re.I | re.S)
MAX = 100


def _norm_name(n):
    return re.sub(r"\s+", " ", str(n or "")).strip(" :|[]")[:60]


class Faehigkeiten(object):
    def __init__(self, app):
        self.app = app
        self.pfad = os.path.join(app.daten, "faehigkeiten.json")
        self.sperre = threading.Lock()

    def alle(self):
        d = dateien.json_lesen(self.pfad, [], protokoll.fehler)
        return [f for f in d if isinstance(f, dict) and isinstance(f.get("name"), str) and isinstance(f.get("auftrag"), str)] \
            if isinstance(d, list) else []

    def finden(self, text):
        """'Name' oder 'Name und Zusatz' -> (faehigkeit, zusatz) oder (None, '')."""
        klein = text.strip().lower()
        for f in sorted(self.alle(), key=lambda x: -len(x["name"])):
            n = f["name"].lower()
            if klein == n or klein.startswith(n + " ") or klein.startswith(n + ":") or klein.startswith(n + ","):
                return f, text.strip()[len(n):].strip(" :,")
        return None, ""

    def speichern(self, name, auftrag, bot="", quelle=""):
        name = _norm_name(name)
        auftrag = str(auftrag or "").strip()
        if len(name) < 2:
            raise JarvisFehler(400, "Name zu kurz.")
        if not auftrag or len(auftrag) > 4000:
            raise JarvisFehler(400, "Auftrag fehlt oder ist zu lang.")
        with self.sperre:
            liste = [f for f in self.alle() if f["name"].lower() != name.lower()]
            if len(liste) >= MAX:
                raise JarvisFehler(400, "Höchstens %d Fähigkeiten." % MAX)
            eintrag = {"name": name, "auftrag": auftrag, "bot": _norm_name(bot), "quelle": quelle[:40],
                       "erstellt": datetime.datetime.now().isoformat(timespec="seconds")}
            liste.append(eintrag)
            dateien.json_schreiben(self.pfad, liste)
        return eintrag

    def loeschen(self, name):
        with self.sperre:
            liste = self.alle()
            neu = [f for f in liste if f["name"].lower() != str(name or "").strip().lower()]
            dateien.json_schreiben(self.pfad, neu)
        return len(liste) - len(neu)

    def ausfuehren(self, f, zusatz, senden, erzwingen=False):
        """Startet die Fähigkeit als Mission. Gibt (status, zusammenfassung, cloud) zurück."""
        missionen = self.app.dienste["missionen"]
        auftrag = f["auftrag"] + (("\nZusatz: " + zusatz) if zusatz else "")
        bot = None
        if f.get("bot"):
            team = self.app.dienste.get("bots")
            bot = team.nach_name(f["bot"]) if team else None
            if bot is None:
                senden({"t": "fehler", "text": "Der Bot %s dieser Fähigkeit existiert nicht mehr." % f["bot"]})
                return "fehler", "", False
        senden({"t": "aktion", "typ": "faehigkeit", "name": f["name"]})
        return missionen.fuehren(auftrag, senden, erzwingen, bot=bot)


def einrichten(app):
    fa = Faehigkeiten(app)
    app.dienste["faehigkeiten"] = fa

    def speichern(a):
        mid = a.daten.get("mission")
        if mid is not None:
            if not isinstance(mid, str):
                raise JarvisFehler(400, "Ungültige Missions-Kennung.")
            m = app.dienste["missionen"].laden(mid)
            if m is None:
                raise JarvisFehler(404, "Mission nicht gefunden.")
            return {"ok": True, "faehigkeit": fa.speichern(a.daten.get("name"), m.get("auftrag"), m.get("bot") or "", mid)}
        return {"ok": True, "faehigkeit": fa.speichern(a.daten.get("name"), a.daten.get("auftrag"), a.daten.get("bot") or "")}

    def loeschen(a):
        return {"ok": True, "geloescht": fa.loeschen(a.daten.get("name"))}

    app.route("GET", "/api/faehigkeiten", lambda a: {"ok": True, "faehigkeiten": fa.alle()})
    app.route("POST", "/api/faehigkeiten", speichern)
    app.route("POST", "/api/faehigkeiten/loeschen", loeschen)
