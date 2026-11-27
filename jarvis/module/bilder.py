# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
"""Modul bilder: Bild-Bots erzeugen Bilder über einen OpenAI-kompatiblen Bilddienst (z. B. OpenAI gpt-image-1).

Einrichten: Bot anlegen, Art „bild“, KI „openai“, eigener Schlüssel (und ggf. eigene Adresse), Modell z. B.
gpt-image-1. Dann im Chat: „@Grafik ein Fuchs im Herbstwald, Aquarell“.

Datenschutz und Kosten:
- Der Bildwunsch geht in die Cloud. Bei „Strikt lokal“ gesperrt. Private Daten im Wunsch: nichts senden (es gibt
  keinen lokalen Bilddienst als Ausweichziel).
- Monatslimit gilt; jedes Bild wird mit dem Preis aus dem Bot gebucht.
- Bilder liegen in daten/bilder/ und werden nur von dort ausgeliefert (strenger Dateiname, nur PNG/JPEG/WebP,
  Inhalt wird an den ersten Bytes geprüft).
"""
import base64
import datetime
import os
import re
import urllib.error
import uuid

from jarvis.ki import anbieter, privat
from jarvis.kern import netz
from jarvis.kern.http import JarvisFehler

NAME = "bilder"
TITEL = "Bilder"
OPTIONEN = []
NAME_RE = re.compile(r"^\d{8}_\d{6}_[0-9a-f]{8}\.(png|jpg|webp)$")
ARTEN = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}


def bildart(daten):
    if daten[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if daten[:3] == b"\xff\xd8\xff":
        return "jpg"
    if daten[:4] == b"RIFF" and daten[8:12] == b"WEBP":
        return "webp"
    return None


class Bilder(object):
    def __init__(self, app):
        self.app = app
        self.ordner = os.path.join(app.daten, "bilder")

    def liste(self):
        if not os.path.isdir(self.ordner):
            return []
        return sorted((n for n in os.listdir(self.ordner) if NAME_RE.match(n)), reverse=True)[:200]

    def speichern(self, daten):
        art = bildart(daten)
        if not art:
            raise anbieter.KIFehler("Der Bilddienst hat kein gültiges Bild geliefert.")
        os.makedirs(self.ordner, exist_ok=True)
        name = "%s_%s.%s" % (datetime.datetime.now().strftime("%Y%m%d_%H%M%S"), uuid.uuid4().hex[:8], art)
        with open(os.path.join(self.ordner, name), "wb") as f:
            f.write(daten)
        return name

    def erzeugen(self, s, bot, wunsch, senden, erzwingen=False):
        """Gibt (text, cloud) zurück, text=None bei Fehler (Fehler wurde gesendet)."""
        team = self.app.dienste["bots"]
        bs = team.einstellungen_fuer(s, bot)
        kosten = self.app.dienste.get("kosten")

        def fehler(t):
            senden({"t": "fehler", "text": "%s: %s" % (bot["name"], t)})
            return None, False
        if bs.get("anbieter") != "openai":
            return fehler("Bild-Bots brauchen einen OpenAI-kompatiblen Dienst (KI des Bots: openai).")
        basis, key = (bs.get("openai_url") or "").rstrip("/"), bs.get("openai_key") or ""
        cloud = anbieter.ist_cloud(bs, "openai")
        if cloud and s.get("strikt_lokal"):
            return fehler("Strikt lokal ist an, der Bilddienst liegt im Internet. Es wurde nichts gesendet.")
        if cloud and s.get("privat_weiche") and not erzwingen:
            gruende = privat.erkennen(wunsch, s.get("privat_woerter"))
            if gruende:
                return fehler("Private Daten im Bildwunsch erkannt (%s). Es gibt keinen lokalen Bilddienst, deshalb wurde "
                              "nichts gesendet." % ", ".join(gruende))
        limit = float(s.get("kosten_limit") or 0)
        preis_usd = kosten.usd_von(bot.get("bild_preis") or 0) if kosten else 0.0     # Preis steht in Euro
        if cloud and kosten and limit and kosten.monat_usd() + preis_usd > kosten.limit_usd():
            return fehler("Das Monatslimit wäre mit diesem Bild überschritten. Es wurde nichts gesendet.")
        modell = bot.get("modell") or "gpt-image-1"
        senden({"t": "bot", "phase": "start", "id": bot["id"], "name": bot["name"], "aufgabe": wunsch[:200],
                "anbieter": "openai", "modell": modell, "cloud": cloud, "wie": "bild"})
        body = {"model": modell, "prompt": wunsch[:4000], "size": bot.get("bild_groesse") or "1024x1024", "n": 1}
        try:
            j = netz.json_anfrage(basis + "/images/generations", erlaubt=anbieter.erlaubt(s), daten=body, zeit=180,
                                  grenze=40_000_000, kopf={"Authorization": "Bearer " + key} if key else None)
            eintrag = ((j.get("data") or [None])[0]) or {}
            if eintrag.get("b64_json"):
                daten = base64.b64decode(eintrag["b64_json"], validate=False)
            elif eintrag.get("url"):
                # Nur aus dem Internet nachladen (kein Umweg auf Geräte im Heimnetz), höchstens 20 MB
                _, _, daten = netz.anfrage(str(eintrag["url"]), erlaubt=(netz.INTERNET,) if cloud else anbieter.erlaubt(s),
                                           zeit=60, grenze=20_000_000)
            else:
                raise anbieter.KIFehler("Der Bilddienst hat kein Bild geschickt.")
            name = self.speichern(daten)
        except urllib.error.HTTPError as e:
            senden({"t": "bot", "phase": "ende", "id": bot["id"], "name": bot["name"], "dauer": 0, "ok": False})
            return fehler(anbieter.fehler_text(e))
        except (anbieter.KIFehler, netz.NetzFehler, ValueError) as e:
            senden({"t": "bot", "phase": "ende", "id": bot["id"], "name": bot["name"], "dauer": 0, "ok": False})
            return fehler(str(e))
        except (urllib.error.URLError, OSError):
            senden({"t": "bot", "phase": "ende", "id": bot["id"], "name": bot["name"], "dauer": 0, "ok": False})
            return fehler("Bilddienst nicht erreichbar.")
        if kosten:
            try:
                kosten.buchen_fest("openai", modell, preis_usd if cloud else 0.0, cloud)
            except OSError:
                pass
        senden({"t": "aktion", "typ": "bild", "url": "/api/bilder/datei?name=" + name, "name": name, "wunsch": wunsch[:200]})
        senden({"t": "bot", "phase": "ende", "id": bot["id"], "name": bot["name"], "dauer": 0, "ok": True})
        return "Bild erstellt: %s (liegt in daten/bilder)." % name, cloud


def einrichten(app):
    b = Bilder(app)
    app.dienste["bilder"] = b

    def datei(a):
        name = a.query.get("name") or ""
        if not NAME_RE.match(name):
            raise JarvisFehler(400, "Ungültiger Bildname.")
        pfad = os.path.join(b.ordner, name)
        if not os.path.isfile(pfad):
            raise JarvisFehler(404, "Bild nicht gefunden.")
        with open(pfad, "rb") as f:
            daten = f.read()
        a.binaer(daten, ARTEN[name.rsplit(".", 1)[1]])
        return None

    app.route("GET", "/api/bilder", lambda a: {"ok": True, "bilder": b.liste()})
    app.route("GET", "/api/bilder/datei", datei)
