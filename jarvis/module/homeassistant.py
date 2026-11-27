# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Modul homeassistant: Geräte per Sprache schalten, dazu Webhooks. Standardmäßig aus.

Nötig: Adresse und „Langlebiger Zugriffstoken“ (Home Assistant: Profil -> Sicherheit).
Läuft ohne KI und ohne KI-Kosten: „Schalte das Wohnzimmerlicht an“, „Stehlampe auf 40 Prozent“, „Ist der Fernseher an?“.

Sicherheit:
- Nur freigegebene Gerätearten. Schlösser (lock) und Alarmanlagen (alarm_control_panel) stehen absichtlich nicht im
  Standard. Ehrlich: Ein Skript in Home Assistant kann sie trotzdem schalten – was deine Skripte tun, legst du dort fest.
- Verneinte Sätze und Erklärfragen schalten nichts. Szenen und Skripte brauchen ein Startwort („Starte Kinoabend“).
- Die KI kann Home Assistant nicht selbst bedienen. Geschaltet wird nur auf deinen eigenen Satz oder eine Routine.
- Bei „Strikt lokal“ nur Adressen auf diesem PC oder im Heimnetz.
"""
import json
import re
import threading
import time
import urllib.error

from jarvis.ki import anbieter
from jarvis.kern import netz
from jarvis.kern.einstellungen import Option
from jarvis.kern.http import JarvisFehler

NAME = "homeassistant"
TITEL = "Home Assistant"
G = "homeassistant"
OPTIONEN = [
    Option("ha_an", "bool", False, G, "Home Assistant", "Geräte per Sprache und Routine schalten. Läuft ohne KI-Kosten."),
    Option("ha_url", "url", "http://homeassistant.local:8123", G, "Adresse"),
    Option("ha_token", "text", "", G, "Zugriffstoken", "Langlebiger Zugriffstoken aus Home Assistant (Profil, Sicherheit).",
           geheim=True, max_laenge=600),
    Option("ha_bereiche", "text", "light, switch, scene, script, media_player, cover, fan, input_boolean", G,
           "Erlaubte Gerätearten", "Schlösser und Alarmanlagen stehen absichtlich nicht drin.", max_laenge=300),
]
AN = re.compile(r"\b(an|ein|anschalten|einschalten|anmachen|aktiviere|aktivieren|starte|starten)\b")
AUS = re.compile(r"\b(aus|ab|ausschalten|abschalten|ausmachen|deaktiviere|deaktivieren|stopp|stoppe)\b")
FRAGE = re.compile(r"^\s*(ist|sind|läuft|laeuft|brennt|wie|was|welche|status)\b|\?\s*$")
START = re.compile(r"\b(los|ausführen|ausfuehren|führe|fuehre|abspielen|starte|starten)\b")
VERNEINT = re.compile(r"\b(nicht|nichts|kein|keine|keinen|keinem|keiner|nie|niemals)\b")
ERKLAER = re.compile(r"^\s*(?:bitte\s+)?(?:erklär\w*|erklaer\w*|beschreib\w*|warum|wieso|weshalb|"
                     r"was\s+(?:macht|passiert|bedeutet|bewirkt|tut)|wie\s+funktioniert)\b")
HOEFLICH = re.compile(r"^\s*(?:bitte\s+)?(?:kannst|könntest|koenntest|würdest|wuerdest|magst)\b")
ZUSTAND = {"on": "an", "off": "aus", "unavailable": "nicht erreichbar", "playing": "spielt", "paused": "pausiert",
           "open": "offen", "closed": "geschlossen", "idle": "bereit"}


class HAFehler(Exception):
    pass


def _norm(t):
    return re.sub(r"[^a-z0-9äöüß ]", "", (t or "").lower()).strip()


class HomeAssistant(object):
    def __init__(self, app):
        self.app = app
        self.cache = {}
        self.sperre = threading.Lock()

    def bereiche(self, s):
        return {b.strip().lower() for b in re.split(r"[,;\s]+", s.get("ha_bereiche") or "") if b.strip()}

    def pruefen(self, s):
        if not s.get("ha_an"):
            return "Home Assistant ist ausgeschaltet."
        if not s.get("ha_url") or not s.get("ha_token"):
            return "Für Home Assistant fehlen Adresse oder Token."
        return ""

    def _abruf(self, s, pfad, daten=None):
        try:
            with netz.oeffnen(s["ha_url"].rstrip("/") + pfad, anbieter.erlaubt(s), daten,
                              {"Authorization": "Bearer " + s["ha_token"]}, zeit=8) as r:
                return json.loads(netz.lesen(r, 5_000_000).decode("utf-8") or "null")
        except netz.ZielGesperrt as e:
            raise HAFehler(("Strikt lokal ist an: " if s.get("strikt_lokal") else "") + str(e))
        except netz.NetzFehler as e:
            raise HAFehler("Home Assistant: " + anbieter.fehler_text(e))
        except urllib.error.HTTPError as e:
            raise HAFehler({401: "Home Assistant lehnt den Token ab.",
                            404: "Home Assistant kennt das Gerät oder den Dienst nicht."}.get(e.code, "Home Assistant meldet Fehler %s." % e.code))
        except (urllib.error.URLError, OSError, ValueError):
            raise HAFehler("Home Assistant ist nicht erreichbar (%s)." % s["ha_url"])

    def geraete(self, s):
        """Alle Geräte der erlaubten Arten. 30 Sekunden zwischengespeichert."""
        key = s["ha_url"]
        with self.sperre:
            hit = self.cache.get(key)
            if hit and time.time() - hit[0] < 30:
                return hit[1]
        erlaubt = self.bereiche(s)
        out = sorted(({"id": e["entity_id"], "name": str((e.get("attributes") or {}).get("friendly_name") or e["entity_id"])[:80],
                       "zustand": str(e.get("state") or "")[:40]}
                      for e in self._abruf(s, "/api/states") or []
                      if isinstance(e, dict) and str(e.get("entity_id", "")).split(".")[0] in erlaubt),
                     key=lambda g: g["name"].lower())
        with self.sperre:
            self.cache[key] = (time.time(), out)
        return out

    def dienst(self, s, dienst, geraet, daten=None):
        fehler = self.pruefen(s)
        if fehler:
            raise HAFehler(fehler)
        m = re.match(r"^([a-z_]+)\.([a-z0-9_]+)$", dienst.strip().lower())
        g = geraet.strip().lower()
        if not m or not re.match(r"^[a-z_]+\.[a-z0-9_]+$", g):
            raise HAFehler("Dienst und Gerät müssen so aussehen: light.turn_on und light.wohnzimmer.")
        if m.group(1) not in self.bereiche(s) or g.split(".")[0] not in self.bereiche(s):
            raise HAFehler("Die Geräteart %s ist nicht freigegeben." % m.group(1))
        if g.split(".")[0] != m.group(1) and m.group(1) not in ("homeassistant",):
            raise HAFehler("Dienst und Gerät passen nicht zusammen.")
        self._abruf(s, "/api/services/%s/%s" % (m.group(1), m.group(2)), dict(daten or {}, entity_id=g))
        with self.sperre:
            self.cache.pop(s["ha_url"], None)

    def routine(self, s, wert):
        """'light.turn_on light.wohnzimmer' oder mit Zusatzdaten 'light.turn_on light.wohnzimmer {"brightness_pct": 40}'."""
        teile = wert.strip().split(None, 2)
        if len(teile) < 2:
            return False, "Die Routine braucht Dienst und Gerät, zum Beispiel light.turn_on light.wohnzimmer"
        try:
            daten = json.loads(teile[2]) if len(teile) > 2 else {}
            if not isinstance(daten, dict) or len(json.dumps(daten)) > 2000:
                return False, "Die Zusatzdaten der Routine müssen ein kurzes JSON-Objekt sein"
            self.dienst(s, teile[0], teile[1], daten)
            return True, "%s geschaltet (%s)" % (teile[1], teile[0])
        except ValueError:
            return False, "Die Zusatzdaten der Routine sind kein gültiges JSON"
        except HAFehler as e:
            return False, str(e).rstrip(".")

    def webhook(self, s, wert):
        """Adresse, optional dahinter JSON. Jarvis schickt einen POST dorthin (Home-Assistant-Webhook, Node-RED …)."""
        url, _, rest = wert.strip().partition(" ")
        try:
            daten = json.loads(rest) if rest.strip() else {}
            with netz.oeffnen(url, anbieter.erlaubt(s), daten, zeit=8) as r:
                return True, "Webhook gesendet (Antwort %s)" % r.status
        except ValueError:
            return False, "Die Zusatzdaten sind kein gültiges JSON"
        except netz.ZielGesperrt as e:
            return False, str(e).rstrip(".")
        except netz.Umleitung:
            return False, "Der Webhook leitet weiter. Jarvis folgt Weiterleitungen nicht"
        except urllib.error.HTTPError as e:
            return False, "Der Webhook antwortet mit Fehler %s" % e.code
        except (urllib.error.URLError, OSError):
            return False, "Der Webhook ist nicht erreichbar"

    def befehl(self, text, s):
        """Erkennt Schaltsätze. Gibt (ok, antwort) zurück oder None, wenn kein Gerät gemeint ist."""
        if self.pruefen(s):
            return None
        try:
            geraete = self.geraete(s)
        except HAFehler:
            return None
        u, n = text.lower(), _norm(text)
        satz = " " + n + " "
        treffer = [g for g in geraete if len(_norm(g["name"])) >= 3 and " " + _norm(g["name"]) + " " in satz]
        if not treffer:
            return None
        g = max(treffer, key=lambda x: len(x["name"]))
        art = g["id"].split(".")[0]
        if VERNEINT.search(n) or ERKLAER.search(n):
            return None
        try:
            if FRAGE.search(u) and not HOEFLICH.search(n):
                return True, "%s ist %s." % (g["name"], ZUSTAND.get(g["zustand"], g["zustand"]))
            proz = re.search(r"(\d{1,3})\s*(?:%|prozent)", u)
            if proz and art == "light":
                wert = max(1, min(100, int(proz.group(1))))
                self.dienst(s, "light.turn_on", g["id"], {"brightness_pct": wert})
                return True, "%s steht auf %d Prozent." % (g["name"], wert)
            if art == "cover" and re.search(r"\b(öffne|oeffne|hoch|auf)\b", u):
                self.dienst(s, "cover.open_cover", g["id"])
                return True, "%s fährt auf." % g["name"]
            if art == "cover" and re.search(r"\b(schließe|schliesse|runter|zu)\b", u):
                self.dienst(s, "cover.close_cover", g["id"])
                return True, "%s fährt zu." % g["name"]
            if art == "media_player" and re.search(r"\b(pause|pausiere|anhalten)\b", u):
                self.dienst(s, "media_player.media_pause", g["id"])
                return True, "%s ist pausiert." % g["name"]
            if art == "media_player" and re.search(r"\b(weiter|fortsetzen|abspielen|play)\b", u):
                self.dienst(s, "media_player.media_play", g["id"])
                return True, "%s spielt weiter." % g["name"]
            if AUS.search(u) and art not in ("scene", "script"):
                self.dienst(s, art + ".turn_off", g["id"])
                return True, "%s ist aus." % g["name"]
            if (art not in ("scene", "script") and AN.search(u)) or (art in ("scene", "script") and START.search(u)):
                self.dienst(s, art + ".turn_on", g["id"])
                return True, ("%s gestartet." if art in ("scene", "script") else "%s ist an.") % g["name"]
        except HAFehler as e:
            return False, str(e)
        return None


def einrichten(app):
    ha = HomeAssistant(app)
    app.dienste["homeassistant"] = ha

    def geraete(a):
        s = app.einstellungen.alle()
        fehler = ha.pruefen(s)
        if fehler:
            return {"ok": False, "fehler": fehler, "geraete": []}
        try:
            return {"ok": True, "geraete": ha.geraete(s)}
        except HAFehler as e:
            raise JarvisFehler(502, str(e))

    app.route("GET", "/api/ha/geraete", geraete)
