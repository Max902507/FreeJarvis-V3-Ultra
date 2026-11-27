# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Modul zeitplaene: Jarvis erledigt Dinge zu festen Zeiten, z. B. jeden Morgen um 7 Uhr ein Briefing.

Arten:
  nachricht    Jarvis bekommt den Text, als hättest du ihn geschrieben (z. B. „Guten Morgen“ -> Briefing)
  mission      Jarvis arbeitet den Text als Mission ab
  faehigkeit   startet eine gespeicherte Fähigkeit (Text = Name)
  workflow     startet einen Workflow aus dem Studio (Text = Name)
Das Ergebnis landet als Gespräch „Zeitplan: Name“ in der Gesprächsliste.

Sicherheit: Ein Zeitplan läuft OHNE Mensch. Jede Freigabe (PC-Aktion, kritisches Werkzeug) wird deshalb sofort
abgelehnt. Alle übrigen Regeln gelten wie immer (Strikt lokal, Privat-Weiche, Kosten- und Missionsgrenzen).
Standardmäßig aus. Jeder Eintrag läuft höchstens einmal pro Tag und Zeitpunkt.
"""
import datetime
import os
import re
import threading
import time

from jarvis.kern import dateien, protokoll
from jarvis.kern.einstellungen import Option
from jarvis.kern.http import JarvisFehler

NAME = "zeitplaene"
TITEL = "Zeitpläne"
G = "zeitplaene"
TAGE = ["mo", "di", "mi", "do", "fr", "sa", "so"]
OPTIONEN = [
    Option("zeitplan_an", "bool", False, G, "Zeitpläne", "Jarvis führt die Einträge zu ihrer Zeit aus, solange er läuft."),
    Option("zeitplaene", "objekte", [], G, "Einträge",
           "Zeit HH:MM. Tage: z. B. mo,di,mi,do,fr oder täglich. Ohne Mensch werden Freigaben abgelehnt.",
           max_eintraege=30, felder=[
               Option("name", "text", "", titel="Name", max_laenge=40),
               Option("zeit", "text", "07:00", titel="Zeit (HH:MM)", max_laenge=5),
               Option("tage", "text", "täglich", titel="Tage", max_laenge=40),
               Option("art", "wahl", "nachricht", titel="Art", wahl=["nachricht", "mission", "faehigkeit", "workflow"],
                      namen={"nachricht": "Nachricht", "mission": "Mission", "faehigkeit": "Fähigkeit", "workflow": "Workflow"}),
               Option("text", "text", "", titel="Text", max_laenge=2000),
               Option("aktiv", "bool", True, titel="Aktiv"),
           ]),
]
ZEIT_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def tage_von(text):
    t = (text or "").lower().replace(" ", "")
    if t in ("", "täglich", "taeglich", "jeden tag", "alle"):
        return set(range(7))
    if t in ("werktags", "mo-fr"):
        return set(range(5))
    if t in ("wochenende", "sa-so", "sa,so"):
        return {5, 6}
    return {TAGE.index(x) for x in re.split(r"[,;/]+", t) if x in TAGE}


def faellig(eintrag, jetzt, stand):
    """True, wenn der Eintrag jetzt laufen soll (Zeit erreicht, heute noch nicht gelaufen, innerhalb von 10 Minuten)."""
    if not eintrag.get("aktiv") or not eintrag.get("name"):
        return False
    m = ZEIT_RE.match(eintrag.get("zeit") or "")
    if not m or jetzt.weekday() not in tage_von(eintrag.get("tage")):
        return False
    soll = jetzt.replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0, microsecond=0)
    schluessel = "%s|%s" % (eintrag["name"], eintrag["zeit"])
    return soll <= jetzt < soll + datetime.timedelta(minutes=10) and stand.get(schluessel) != jetzt.date().isoformat()


class Sammler(object):
    """Ersatz für den Browser: sammelt Ereignisse. ohne_mensch = True -> Freigaben werden abgelehnt."""
    ohne_mensch = True

    def __init__(self):
        self.ereignisse = []

    def __call__(self, ereignis):
        self.ereignisse.append(ereignis)


class Zeitplaene(object):
    def __init__(self, app):
        self.app = app
        self.pfad = os.path.join(app.daten, "zeitplan_stand.json")
        self.sperre = threading.Lock()

    def stand(self):
        d = dateien.json_lesen(self.pfad, {})
        return d if isinstance(d, dict) else {}

    def ausfuehren(self, eintrag):
        """Führt einen Eintrag ohne Mensch aus und legt das Ergebnis als Gespräch ab. Gibt die Ereignisse zurück."""
        from jarvis.module import chat
        gs = self.app.dienste["gespraeche"]
        sammler = Sammler()
        g = gs.neu()
        g["titel"] = "Zeitplan: %s" % eintrag["name"]
        g["zeitplan"] = eintrag["name"]
        art, text = eintrag.get("art"), (eintrag.get("text") or "").strip()
        try:
            if art == "nachricht":
                chat.gespraech_fuehren(self.app, gs, g, text or "Guten Morgen", False, sammler)
            else:
                g["nachrichten"].append(chat.nachricht("user", "[%s] %s" % (art, text)))
                if art == "mission":
                    status, zus, cloud = self.app.dienste["missionen"].fuehren(text, sammler)
                elif art == "workflow":
                    wf = self.app.dienste["workflows"].finden(text)
                    if wf is None:
                        status, zus, cloud = "fehler", "Den Workflow %s gibt es nicht." % text[:40], False
                    else:
                        status, zus = self.app.dienste["workflows"].ausfuehren(wf, "", sammler)
                        cloud = False
                else:
                    fa = self.app.dienste["faehigkeiten"]
                    f, zusatz = fa.finden(text)
                    if f is None:
                        status, zus, cloud = "fehler", "Die Fähigkeit %s gibt es nicht." % text[:40], False
                    else:
                        status, zus, cloud = fa.ausfuehren(f, zusatz, sammler)
                fehler = [e["text"] for e in sammler.ereignisse if e.get("t") == "fehler"]
                g["nachrichten"].append(chat.nachricht("assistant", zus or "; ".join(fehler) or status,
                                                       "cloud" if cloud else "lokal", mission=status))
                gs.speichern(g)
        except Exception as e:                       # ein Zeitplan darf Jarvis nie abstürzen lassen
            protokoll.fehler("Zeitplan %s: %s: %s" % (eintrag.get("name"), type(e).__name__, e))
        with self.sperre:
            st = self.stand()
            st["%s|%s" % (eintrag["name"], eintrag.get("zeit"))] = datetime.date.today().isoformat()
            st["_zuletzt_" + eintrag["name"]] = datetime.datetime.now().isoformat(timespec="seconds")
            dateien.json_schreiben(self.pfad, st)
        return sammler.ereignisse

    def pruefen(self, jetzt=None):
        """Einmal nachsehen, was fällig ist, und es ausführen. Gibt die Namen der gestarteten Einträge zurück."""
        s = self.app.einstellungen.alle()
        if not s.get("zeitplan_an"):
            return []
        jetzt = jetzt or datetime.datetime.now()
        st = self.stand()
        gestartet = []
        for e in s.get("zeitplaene") or []:
            if faellig(e, jetzt, st):
                gestartet.append(e["name"])
                self.ausfuehren(e)
        return gestartet

    def laeufer(self):
        while True:
            try:
                self.pruefen()
            except Exception as e:
                protokoll.fehler("Zeitpläne: %s" % e)
            time.sleep(30)


def einrichten(app):
    zp = Zeitplaene(app)
    app.dienste["zeitplaene"] = zp
    app.hintergrund.append(zp.laeufer)

    def jetzt(a):
        """Einen Eintrag sofort ausführen (zum Ausprobieren). Läuft ebenfalls ohne Freigaben."""
        name = a.daten.get("name")
        e = next((x for x in app.einstellungen.wert("zeitplaene") if isinstance(name, str) and x.get("name") == name), None)
        if e is None:
            raise JarvisFehler(404, "Zeitplan nicht gefunden.")
        ereignisse = zp.ausfuehren(e)
        return {"ok": True, "fehler": [x.get("text") for x in ereignisse if x.get("t") == "fehler"][:5],
                "abgelehnt": len([x for x in ereignisse if x.get("typ") == "freigabe_abgelehnt"])}

    app.route("POST", "/api/zeitplaene/jetzt", jetzt)
    app.route("GET", "/api/zeitplaene/stand", lambda a: {"ok": True, "stand": zp.stand()})
