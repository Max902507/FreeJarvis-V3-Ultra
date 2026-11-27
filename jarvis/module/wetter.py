# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Modul wetter: aktuelles Wetter und Tagesvorschau über Open-Meteo (ohne Schlüssel).

Gesendet wird nur der Ortsname (zur Ortssuche) bzw. die Koordinaten. Bei „Strikt lokal“ wird nichts abgerufen.
"""
import threading
import time
import urllib.parse

from jarvis.kern import netz
from jarvis.kern.einstellungen import Option

NAME = "wetter"
TITEL = "Wetter"
OPTIONEN = [
    Option("ort", "text", "Berlin", "allgemein", "Ort für Wetter", "Stadt oder Ort, z. B. Hamburg oder 80331 München.",
           max_laenge=80),
]
GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"       # in Tests überschrieben
WETTER_URL = "https://api.open-meteo.com/v1/forecast"
ERLAUBT = (netz.INTERNET,)                                      # nur Internet: kein Umweg auf Geräte im Heimnetz
WMO = {0: ("klar", "sonne"), 1: ("überwiegend klar", "sonne"), 2: ("teils bewölkt", "wolkig"), 3: ("bedeckt", "bedeckt"),
       45: ("Nebel", "nebel"), 48: ("Nebel", "nebel"), 51: ("leichter Nieselregen", "regen"), 53: ("Nieselregen", "regen"),
       55: ("Nieselregen", "regen"), 56: ("gefrierender Nieselregen", "regen"), 57: ("gefrierender Nieselregen", "regen"),
       61: ("leichter Regen", "regen"), 63: ("Regen", "regen"), 65: ("starker Regen", "regen"),
       66: ("gefrierender Regen", "regen"), 67: ("gefrierender Regen", "regen"), 71: ("leichter Schneefall", "schnee"),
       73: ("Schneefall", "schnee"), 75: ("starker Schneefall", "schnee"), 77: ("Schneegriesel", "schnee"),
       80: ("Regenschauer", "regen"), 81: ("Regenschauer", "regen"), 82: ("heftige Regenschauer", "regen"),
       85: ("Schneeschauer", "schnee"), 86: ("Schneeschauer", "schnee"), 95: ("Gewitter", "gewitter"),
       96: ("Gewitter mit Hagel", "gewitter"), 99: ("Gewitter mit Hagel", "gewitter")}


class Wetter(object):
    def __init__(self, app):
        self.app = app
        self.cache = {}
        self.sperre = threading.Lock()

    def _gemerkt(self, key, sek, fn):
        with self.sperre:
            hit = self.cache.get(key)
            if hit and time.time() - hit[0] < sek:
                return hit[1]
        wert = fn()
        with self.sperre:
            self.cache[key] = (time.time(), wert)
        return wert

    def ort_suchen(self, ort):
        def holen():
            q = urllib.parse.urlencode({"name": ort, "count": 1, "language": "de", "format": "json"})
            j = netz.json_anfrage(GEO_URL + "?" + q, erlaubt=ERLAUBT, zeit=8, grenze=200_000)
            r = (j.get("results") or [None])[0]
            if not isinstance(r, dict):
                raise ValueError("Ort '%s' nicht gefunden" % ort)
            return float(r["latitude"]), float(r["longitude"]), str(r.get("name") or ort)[:80]
        return self._gemerkt("geo:" + ort.lower(), 86400, holen)

    def jetzt(self):
        s = self.app.einstellungen.alle()
        ort = (s.get("ort") or "Berlin").strip()
        if s.get("strikt_lokal"):
            return {"fehler": "Strikt lokal ist an, deshalb wird kein Wetter aus dem Internet geladen.", "ort": ort}

        def holen():
            lat, lon, name = self.ort_suchen(ort)
            q = urllib.parse.urlencode({"latitude": lat, "longitude": lon,
                                        "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m,is_day",
                                        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                                        "timezone": "auto", "forecast_days": 1})
            j = netz.json_anfrage(WETTER_URL + "?" + q, erlaubt=ERLAUBT, zeit=8, grenze=200_000)
            c, d = j["current"], j.get("daily") or {}
            text, symbol = WMO.get(int(c["weather_code"]), ("wechselhaft", "wolkig"))
            if symbol == "sonne" and not c.get("is_day", 1):
                symbol = "mond"

            def erst(k):
                v = (d.get(k) or [None])[0]
                return None if v is None else round(float(v))
            return {"ort": name, "temp": round(float(c["temperature_2m"])), "gefuehlt": round(float(c["apparent_temperature"])),
                    "text": text, "symbol": symbol, "wind": round(float(c.get("wind_speed_10m") or 0)),
                    "tmax": erst("temperature_2m_max"), "tmin": erst("temperature_2m_min"),
                    "regen": erst("precipitation_probability_max"), "quelle": "Open-Meteo"}
        try:
            return self._gemerkt("wetter:" + ort.lower(), 600, holen)
        except Exception as e:
            return {"fehler": (str(e)[:160] or type(e).__name__), "ort": ort}


def satz(w):
    if w.get("fehler"):
        return "Wetter für %s: nicht abrufbar (%s). Sag ehrlich, dass das Wetter gerade nicht lädt." % (w.get("ort"), w["fehler"])
    t = "Wetter in %s jetzt: %s Grad (gefühlt %s), %s, Wind %s km/h" % (w["ort"], w["temp"], w["gefuehlt"], w["text"], w["wind"])
    if w.get("tmax") is not None:
        t += ", heute %s bis %s Grad" % (w["tmin"], w["tmax"])
    if w.get("regen") is not None:
        t += ", Regenwahrscheinlichkeit bis %s Prozent" % w["regen"]
    return t + ". Quelle: Open-Meteo."


def kurzsatz(w):
    """Fertige Antwort ohne KI (Sparmodus)."""
    if w.get("fehler"):
        return "Das Wetter lädt gerade nicht: %s." % w["fehler"]
    t = "In %s sind es %s Grad, %s." % (w["ort"], w["temp"], w["text"])
    if w.get("tmax") is not None:
        t += " Heute %s bis %s Grad." % (w["tmin"], w["tmax"])
    return t


def einrichten(app):
    w = Wetter(app)
    app.dienste["wetter"] = w
    app.route("GET", "/api/wetter", lambda a: dict(w.jetzt(), ok=True))
